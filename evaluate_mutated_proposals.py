#!/usr/bin/env python3
"""Run mutated proposal files through the pipeline and compare with gold labels.

The suite is intentionally local and deterministic. It does not call OpenAI:
each proposal gets an empty assertion JSON and run_single_proposal_test.py uses
its raw-article fallback to exercise retrieval, rules, deduplication and formal
post-processing against the SQLite assertion database.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
import re


DEFAULT_DATASET_DIR = Path("synthetic_proposals_v1")
DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_RUNNER = Path("run_single_proposal_test.py")
DEFAULT_OUT_DIR = Path("synthetic_proposals_v1/eval_results")

POSITIVE_STATUSES = {"conflict", "needs_verifier", "uncertain"}
RED_STATUSES = {"conflict"}
YELLOW_STATUSES = {"needs_verifier", "uncertain"}
ARTICLE_HEADER_RE = re.compile(r"(?im)^\s*(?:\u010clan|Clan)\s+(\d+[a-zA-Z_]*)(?:\s*\.)?")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate synthetic mutated proposal reports against gold labels.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--gold", type=Path, default=None)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--runner", type=Path, default=DEFAULT_RUNNER)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--case-id", action="append", default=[])
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--run", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=8)
    parser.add_argument("--retrieve-internal-pool", type=int, default=160)
    parser.add_argument("--char-similarity-limit", type=int, default=80)
    parser.add_argument("--timing-detail", choices=["none", "phase", "assertion"], default="none")
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(num: int | float, den: int | float) -> float:
    return round((float(num) / float(den) * 100.0), 2) if den else 0.0


def slug_path(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in {"_", "-", "."} else "_" for ch in value)


def selected_docs(gold: dict[str, Any], args: argparse.Namespace) -> list[dict[str, Any]]:
    docs = list(gold.get("documents") or [])
    if args.case_id:
        wanted = set(args.case_id)
        docs = [doc for doc in docs if doc.get("case_id") in wanted or Path(str(doc.get("filename") or "")).stem in wanted]
    if args.limit is not None:
        docs = docs[: args.limit]
    return docs


def compact_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def strip_qa_markers(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if line.strip() != "=======")


def document_context_text(text: str, max_chars: int = 2200) -> str:
    match = ARTICLE_HEADER_RE.search(text)
    if match:
        preamble = compact_ws(text[: match.start()])
        if preamble:
            return preamble[:max_chars]
    return compact_ws(text)[:max_chars]


def iter_article_sections(text: str) -> list[tuple[str, str]]:
    matches = list(ARTICLE_HEADER_RE.finditer(text))
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        article_num = match.group(1)
        article_text = compact_ws(text[match.start() : end])
        if article_text:
            sections.append((article_num, article_text))
    return sections


def proposal_doc_id(path: Path) -> str:
    return f"PROPOSAL_{slug_path(path.stem)}"


def article_assertions(proposal_txt: Path) -> list[dict[str, Any]]:
    text = strip_qa_markers(proposal_txt.read_text(encoding="utf-8"))
    doc_id = proposal_doc_id(proposal_txt)
    context = document_context_text(text)
    assertions = []
    for article_num, article_text in iter_article_sections(text):
        structured = infer_article_structure(article_num, article_text)
        assertions.append(
            {
                "id": f"{doc_id}_article_{article_num}",
                "doc_id": doc_id,
                "source_path": str(proposal_txt),
                "document_context_text": context,
                "source_text": article_text,
                "article_num": article_num,
                "raw_source_fallback": True,
                "subject": structured["subject"],
                "action": structured["action"],
                "object": structured["object"],
                "conditions": [],
                "exceptions": [],
                "scope": {},
                "norm_polarity": structured["norm_polarity"],
                "hierarchy_level": "law",
                "temporal": {},
                "sanction": structured["sanction"],
                "validity": {},
            }
        )
    return assertions


def strip_article_heading(article_text: str) -> str:
    return compact_ws(ARTICLE_HEADER_RE.sub("", article_text, count=1))


def infer_article_structure(article_num: str, article_text: str) -> dict[str, Any]:
    body = strip_article_heading(article_text)
    definition_matches = list(
        re.finditer(
            r"(?is)(?:u\s+smislu\s+ovog\s+propisa,\s*)?(?P<subject>[^.;]{2,180}?)\s+(?:označava|oznacava|znači|znaci|jeste|podrazumeva)\s+(?P<object>[^.]+)",
            body,
        )
    )
    if definition_matches:
        definition = definition_matches[-1]
        subject = compact_ws(definition.group("subject"))
        obj = compact_ws(definition.group("object"))
        return {
            "subject": {"text": subject, "normalized": subject},
            "action": {"action_type": "definition", "modality": "definition"},
            "object": {"text": obj, "normalized": obj},
            "norm_polarity": "definition",
            "sanction": {},
        }

    sanction_match = re.search(
        r"(?is)(?P<sanction>(?:novčana|novcana|zatvorska)?\s*kazna[^.;]*|kazniće se[^.;]*|kaznice se[^.;]*|izriče se[^.;]*kazna[^.;]*)",
        body,
    )
    if sanction_match:
        sanction_text = compact_ws(sanction_match.group("sanction"))
        subject = compact_ws(body[: sanction_match.start()] or f"Član {article_num}")
        return {
            "subject": {"text": subject, "normalized": subject},
            "action": {"action_type": "sanction", "modality": "sanction"},
            "object": {"text": body, "normalized": body},
            "norm_polarity": "sanction",
            "sanction": {"exists": True, "text": sanction_text, "type": sanction_text, "amount": sanction_text},
        }

    return {
        "subject": {"text": f"Clan {article_num}", "normalized": f"clan {article_num}"},
        "action": {"action_type": "obligation", "modality": "unspecified"},
        "object": {"text": article_text, "normalized": article_text},
        "norm_polarity": "obligation",
        "sanction": {},
    }


def ensure_article_assertions(path: Path, proposal_txt: Path, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if overwrite or not path.exists():
        write_json(path, article_assertions(proposal_txt))


def runner_paths(args: argparse.Namespace, filename: str) -> dict[str, Path]:
    stem = Path(filename).stem
    safe_stem = slug_path(stem)
    return {
        "assertions": args.out_dir / "assertions" / f"{safe_stem}.assertions.json",
        "report_json": args.out_dir / "reports" / f"{safe_stem}.conflict_report.json",
        "report_md": args.out_dir / "reports" / f"{safe_stem}.CONFLICT_REPORT.md",
        "log": args.out_dir / "logs" / f"{safe_stem}.log",
        "pipeline_dir": args.out_dir / "pipeline_output",
    }


def run_one(doc: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    filename = str(doc.get("filename") or "")
    proposal_txt = args.dataset_dir / "proposals" / filename
    paths = runner_paths(args, filename)
    if not proposal_txt.exists():
        return {"filename": filename, "ok": False, "error": f"Missing proposal file: {proposal_txt}"}
    if paths["report_json"].exists() and not args.overwrite:
        return {"filename": filename, "ok": True, "reused": True, "report_json": str(paths["report_json"])}
    if not args.run:
        return {"filename": filename, "ok": False, "error": f"Missing report and --no-run was set: {paths['report_json']}"}

    ensure_article_assertions(paths["assertions"], proposal_txt, args.overwrite)
    paths["report_json"].parent.mkdir(parents=True, exist_ok=True)
    paths["log"].parent.mkdir(parents=True, exist_ok=True)
    paths["pipeline_dir"].mkdir(parents=True, exist_ok=True)

    cmd = [
        args.python,
        str(args.runner),
        "--proposal-txt",
        str(proposal_txt),
        "--proposal-json",
        str(paths["assertions"]),
        "--out-dir",
        str(paths["pipeline_dir"]),
        "--out-json",
        str(paths["report_json"]),
        "--out-md",
        str(paths["report_md"]),
        "--db",
        str(args.db),
        "--top-k",
        str(args.top_k),
        "--max-rule-rank",
        str(args.max_rule_rank),
        "--retrieve-internal-pool",
        str(args.retrieve_internal_pool),
        "--char-similarity-limit",
        str(args.char_similarity_limit),
        "--timing-detail",
        args.timing_detail,
        "--no-timing-log",
    ]
    started = time.perf_counter()
    completed = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = time.perf_counter() - started
    log_text = [
        "COMMAND:",
        " ".join(cmd),
        "",
        f"EXIT: {completed.returncode}",
        f"ELAPSED_SECONDS: {elapsed:.3f}",
        "",
        "STDOUT:",
        completed.stdout,
        "",
        "STDERR:",
        completed.stderr,
    ]
    paths["log"].write_text("\n".join(log_text), encoding="utf-8")
    return {
        "filename": filename,
        "ok": completed.returncode == 0,
        "reused": False,
        "elapsed_seconds": round(elapsed, 3),
        "report_json": str(paths["report_json"]),
        "log": str(paths["log"]),
        "error": "" if completed.returncode == 0 else f"runner exited {completed.returncode}",
    }


def run_reports(docs: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.workers <= 1:
        results = []
        for index, doc in enumerate(docs, 1):
            result = run_one(doc, args)
            print(f"[{index}/{len(docs)}] {doc.get('filename')} ok={result.get('ok')} reused={result.get('reused', False)}", flush=True)
            results.append(result)
        return results

    results_by_filename: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_map = {executor.submit(run_one, doc, args): str(doc.get("filename") or "") for doc in docs}
        for index, future in enumerate(as_completed(future_map), 1):
            filename = future_map[future]
            result = future.result()
            print(f"[{index}/{len(docs)}] {filename} ok={result.get('ok')} reused={result.get('reused', False)}", flush=True)
            results_by_filename[filename] = result
    return [results_by_filename[str(doc.get("filename") or "")] for doc in docs]


def proposal_article(case: dict[str, Any], finding: dict[str, Any]) -> str:
    proposal = finding.get("proposal") or case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "")
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    if "_article_" in assertion_id:
        return assertion_id.rsplit("_article_", 1)[-1].split("_", 1)[0]
    parts = assertion_id.rsplit("_", 2)
    return parts[1] if len(parts) == 3 else ""


def first_text(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def prediction_items(report: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for case in report.get("cases") or []:
        for finding in case.get("findings") or []:
            status = str(finding.get("final_status") or "")
            if status not in POSITIVE_STATUSES:
                continue
            src = finding.get("existing_source") or {}
            existing = finding.get("existing") or {}
            rule = finding.get("rule_result") or {}
            evidence = finding.get("evidence") or {}
            items.append(
                {
                    "status": status,
                    "severity": "red" if status in RED_STATUSES else "yellow",
                    "proposal_article": proposal_article(case, finding),
                    "proposal_assertion_id": first_text(case.get("proposal_assertion_id"), finding.get("proposal_assertion_id")),
                    "existing_assertion_uid": first_text(src.get("assertion_uid"), existing.get("assertion_uid")),
                    "existing_assertion_id": first_text(src.get("assertion_id"), existing.get("assertion_id"), existing.get("id")),
                    "existing_doc_id": first_text(src.get("doc_id"), existing.get("doc_id")),
                    "existing_article": first_text(src.get("article_num"), existing.get("article_num")),
                    "conflict_type": first_text(rule.get("conflict_type"), rule.get("rule_id")),
                    "rule_id": first_text(rule.get("rule_id")),
                    "rank": finding.get("rank"),
                    "final_reason": finding.get("final_reason") or "",
                    "proposal_quote": evidence.get("proposal_quote") or "",
                    "existing_quote": evidence.get("existing_quote") or "",
                    "dedup_status": finding.get("dedup_status") or "",
                }
            )
    return items


def expected_items(doc: dict[str, Any], key: str) -> list[dict[str, Any]]:
    values = []
    for item in doc.get(key) or []:
        copied = dict(item)
        copied["filename"] = doc.get("filename")
        copied["case_id"] = doc.get("case_id")
        values.append(copied)
    return values


def compatible_type(expected: dict[str, Any], predicted: dict[str, Any]) -> bool:
    expected_type = str(expected.get("conflict_type") or expected.get("mutation_type") or expected.get("rule_id") or "")
    predicted_type = str(predicted.get("conflict_type") or predicted.get("rule_id") or "")
    if not expected_type or not predicted_type:
        return True
    if expected_type == predicted_type:
        return True
    broad_material = {
        "changed_competent_institution",
        "competence_transfer",
        "changed_norm_subject",
        "material_object_changed",
        "definition_changed",
        "hierarchy_conflict",
        "wrong_reference",
        "material_norm_text_changed",
        "MATERIAL_TEXT_CHANGED_001",
    }
    if expected_type in broad_material and predicted_type in broad_material:
        return True
    if expected_type == "deadline_conflict" and predicted_type in {"DEADLINE_CONFLICT_001", "deadline_conflict"}:
        return True
    return False


def match_score(expected: dict[str, Any], predicted: dict[str, Any], *, require_type: bool = False) -> int:
    if str(expected.get("proposal_article") or "") != str(predicted.get("proposal_article") or ""):
        return 0
    if require_type and not compatible_type(expected, predicted):
        return 0
    score = 0
    if expected.get("existing_assertion_uid") and expected.get("existing_assertion_uid") == predicted.get("existing_assertion_uid"):
        score = 120
    elif expected.get("existing_assertion_id") and expected.get("existing_assertion_id") == predicted.get("existing_assertion_id"):
        score = 110
    elif (
        expected.get("existing_doc_id")
        and expected.get("existing_article")
        and expected.get("existing_doc_id") == predicted.get("existing_doc_id")
        and str(expected.get("existing_article")) == str(predicted.get("existing_article"))
    ):
        score = 90
    if not score:
        return 0
    if compatible_type(expected, predicted):
        score += 10
    if predicted.get("status") == "conflict":
        score += 3
    return score


def greedy_match(
    expected: list[dict[str, Any]],
    predicted: list[dict[str, Any]],
    allowed_statuses: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[int]]:
    available = {index for index, item in enumerate(predicted) if item.get("status") in allowed_statuses}
    matches: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    for expected_item in expected:
        best_index = None
        best_score = 0
        for index in available:
            score = match_score(expected_item, predicted[index])
            if score > best_score:
                best_index = index
                best_score = score
        if best_index is None:
            unmatched.append(expected_item)
            continue
        available.remove(best_index)
        matches.append(
            {
                "expected": expected_item,
                "predicted": predicted[best_index],
                "score": best_score,
                "type_compatible": compatible_type(expected_item, predicted[best_index]),
            }
        )
    matched_indices = {predicted.index(match["predicted"]) for match in matches}
    return matches, unmatched, matched_indices


def predictions_matching_any(predictions: list[dict[str, Any]], expected: list[dict[str, Any]]) -> set[int]:
    matched = set()
    for index, predicted in enumerate(predictions):
        if any(match_score(expected_item, predicted) > 0 for expected_item in expected):
            matched.add(index)
    return matched


def evaluate_doc(doc: dict[str, Any], report_path: Path) -> dict[str, Any]:
    expected_conflicts = expected_items(doc, "expected_conflicts")
    expected_non_conflicts = expected_items(doc, "expected_non_conflicts")
    report = read_json(report_path)
    predicted = prediction_items(report)

    strict_matches, strict_unmatched, strict_indices = greedy_match(expected_conflicts, predicted, RED_STATUSES)
    surfaced_matches, surfaced_unmatched, surfaced_indices = greedy_match(expected_conflicts, predicted, POSITIVE_STATUSES)

    red_indices = {index for index, item in enumerate(predicted) if item.get("status") in RED_STATUSES}
    yellow_indices = {index for index, item in enumerate(predicted) if item.get("status") in YELLOW_STATUSES}
    expected_conflict_pred_indices = predictions_matching_any(predicted, expected_conflicts)
    expected_non_conflict_pred_indices = predictions_matching_any(predicted, expected_non_conflicts)

    red_fp_indices = sorted(red_indices - strict_indices)
    red_fp_non_conflict_indices = [index for index in red_fp_indices if index in expected_non_conflict_pred_indices]
    red_fp_unmatched_indices = [index for index in red_fp_indices if index not in expected_non_conflict_pred_indices]
    yellow_noise_indices = sorted(yellow_indices - surfaced_indices)
    yellow_noise_non_conflict_indices = [index for index in yellow_noise_indices if index in expected_non_conflict_pred_indices]

    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    strict_matched_expected_ids = {id(match["expected"]) for match in strict_matches}
    surfaced_matched_expected_ids = {id(match["expected"]) for match in surfaced_matches}
    for item in expected_conflicts:
        mutation_type = str(item.get("mutation_type") or item.get("conflict_type") or "")
        by_mutation[mutation_type]["expected_conflicts"] += 1
        if id(item) in strict_matched_expected_ids:
            by_mutation[mutation_type]["strict_tp"] += 1
        if id(item) in surfaced_matched_expected_ids:
            by_mutation[mutation_type]["surfaced_tp"] += 1
    for item in expected_non_conflicts:
        mutation_type = str(item.get("mutation_type") or item.get("conflict_type") or "")
        by_mutation[mutation_type]["expected_non_conflicts"] += 1

    return {
        "filename": doc.get("filename"),
        "case_id": doc.get("case_id"),
        "report_path": str(report_path),
        "counts": {
            "expected_conflicts": len(expected_conflicts),
            "expected_non_conflicts": len(expected_non_conflicts),
            "predicted_red": len(red_indices),
            "predicted_yellow": len(yellow_indices),
            "strict_tp": len(strict_matches),
            "surfaced_tp": len(surfaced_matches),
            "strict_fn": len(strict_unmatched),
            "surfaced_fn": len(surfaced_unmatched),
            "red_fp": len(red_fp_indices),
            "red_fp_on_expected_non_conflict": len(red_fp_non_conflict_indices),
            "red_fp_unmatched": len(red_fp_unmatched_indices),
            "yellow_noise": len(yellow_noise_indices),
            "yellow_noise_on_expected_non_conflict": len(yellow_noise_non_conflict_indices),
            "predicted_on_expected_conflict": len(expected_conflict_pred_indices),
        },
        "strict_matches": strict_matches,
        "surfaced_matches": surfaced_matches,
        "strict_unmatched": strict_unmatched,
        "surfaced_unmatched": surfaced_unmatched,
        "red_false_positives": [predicted[index] for index in red_fp_indices],
        "yellow_noise": [predicted[index] for index in yellow_noise_indices],
        "by_mutation": {key: dict(value) for key, value in sorted(by_mutation.items())},
    }


def summarize(doc_results: list[dict[str, Any]], run_results: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    counts = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    failures = []
    for result in doc_results:
        counts.update(result["counts"])
        for mutation_type, stats in result.get("by_mutation", {}).items():
            by_mutation[mutation_type].update(stats)
        if result["counts"].get("strict_fn") or result["counts"].get("red_fp"):
            failures.append(
                {
                    "filename": result["filename"],
                    "counts": result["counts"],
                    "strict_unmatched": result.get("strict_unmatched", [])[:5],
                    "red_false_positives": result.get("red_false_positives", [])[:5],
                }
            )

    run_counts = Counter("ok" if item.get("ok") else "failed" for item in run_results)
    run_counts["reused"] = sum(1 for item in run_results if item.get("reused"))
    metrics = {
        "strict_precision_red": pct(counts["strict_tp"], counts["predicted_red"]),
        "strict_recall_red": pct(counts["strict_tp"], counts["expected_conflicts"]),
        "surfaced_recall_red_or_yellow": pct(counts["surfaced_tp"], counts["expected_conflicts"]),
        "red_false_positive_rate_vs_red": pct(counts["red_fp"], counts["predicted_red"]),
        "no_conflict_red_fp_rate": pct(counts["red_fp_on_expected_non_conflict"], counts["expected_non_conflicts"]),
    }
    by_mutation_payload = {}
    for mutation_type, stats in sorted(by_mutation.items()):
        expected_conflicts = stats.get("expected_conflicts", 0)
        by_mutation_payload[mutation_type] = {
            **dict(stats),
            "strict_recall_red": pct(stats.get("strict_tp", 0), expected_conflicts),
            "surfaced_recall": pct(stats.get("surfaced_tp", 0), expected_conflicts),
        }
    return {
        "dataset_dir": str(args.dataset_dir),
        "out_dir": str(args.out_dir),
        "db": str(args.db),
        "runner": str(args.runner),
        "parameters": {
            "top_k": args.top_k,
            "max_rule_rank": args.max_rule_rank,
            "retrieve_internal_pool": args.retrieve_internal_pool,
            "char_similarity_limit": args.char_similarity_limit,
            "workers": args.workers,
        },
        "run_counts": dict(run_counts),
        "counts": dict(counts),
        "metrics": metrics,
        "by_mutation": by_mutation_payload,
        "failure_samples": failures[:30],
    }


def write_markdown(path: Path, summary: dict[str, Any]) -> None:
    counts = summary["counts"]
    metrics = summary["metrics"]
    lines = [
        "# Mutated Proposal Evaluation",
        "",
        f"- dataset: `{summary['dataset_dir']}`",
        f"- out_dir: `{summary['out_dir']}`",
        f"- db: `{summary['db']}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| strict_precision_red | {metrics['strict_precision_red']}% |",
        f"| strict_recall_red | {metrics['strict_recall_red']}% |",
        f"| surfaced_recall_red_or_yellow | {metrics['surfaced_recall_red_or_yellow']}% |",
        f"| red_false_positive_rate_vs_red | {metrics['red_false_positive_rate_vs_red']}% |",
        f"| no_conflict_red_fp_rate | {metrics['no_conflict_red_fp_rate']}% |",
        "",
        "## Counts",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for key, value in sorted(counts.items()):
        lines.append(f"| {key} | {value} |")

    lines.extend(["", "## By Mutation", "", "| Mutation | Expected conflicts | Strict TP | Surfaced TP | Strict recall | Surfaced recall | Expected non-conflicts |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for mutation_type, stats in summary.get("by_mutation", {}).items():
        lines.append(
            f"| `{mutation_type}` | {stats.get('expected_conflicts', 0)} | {stats.get('strict_tp', 0)} | "
            f"{stats.get('surfaced_tp', 0)} | {stats.get('strict_recall_red', 0)}% | "
            f"{stats.get('surfaced_recall', 0)}% | {stats.get('expected_non_conflicts', 0)} |"
        )

    failures = summary.get("failure_samples") or []
    if failures:
        lines.extend(["", "## Failure Samples", ""])
        for failure in failures[:20]:
            lines.append(f"### `{failure['filename']}`")
            lines.append(f"- counts: `{failure['counts']}`")
            for item in failure.get("strict_unmatched", [])[:3]:
                lines.append(
                    f"- FN article `{item.get('proposal_article')}` mutation `{item.get('mutation_type')}` "
                    f"existing `{item.get('existing_doc_id')}` article `{item.get('existing_article')}`"
                )
            for item in failure.get("red_false_positives", [])[:3]:
                lines.append(
                    f"- FP article `{item.get('proposal_article')}` status `{item.get('status')}` "
                    f"existing `{item.get('existing_doc_id')}` article `{item.get('existing_article')}` "
                    f"type `{item.get('conflict_type')}`"
                )
            lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    args.gold = args.gold or (args.dataset_dir / "gold_labels.json")
    args.out_json = args.out_json or (args.out_dir / "mutated_proposal_eval.json")
    args.out_md = args.out_md or (args.out_dir / "MUTATED_PROPOSAL_EVAL.md")
    gold = read_json(args.gold)
    docs = selected_docs(gold, args)
    if not docs:
        raise SystemExit("No documents selected.")

    started = time.perf_counter()
    run_results = run_reports(docs, args)
    failures = [item for item in run_results if not item.get("ok")]
    if failures:
        write_json(args.out_dir / "run_failures.json", failures)
        print(f"Runner failures: {len(failures)} -> {args.out_dir / 'run_failures.json'}", file=sys.stderr)
        return 1

    doc_results = []
    for doc in docs:
        report_path = runner_paths(args, str(doc.get("filename") or ""))["report_json"]
        doc_results.append(evaluate_doc(doc, report_path))

    summary = summarize(doc_results, run_results, args)
    summary["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    payload = {"summary": summary, "documents": doc_results, "runs": run_results}
    write_json(args.out_json, payload)
    write_markdown(args.out_md, summary)
    print(
        "Done. "
        f"strict_precision={summary['metrics']['strict_precision_red']}%, "
        f"strict_recall={summary['metrics']['strict_recall_red']}%, "
        f"surfaced_recall={summary['metrics']['surfaced_recall_red_or_yellow']}% -> {args.out_md}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
