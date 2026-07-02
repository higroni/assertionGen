#!/usr/bin/env python3
"""Export reviewed UI feedback into pair-level training material.

The UI database is the source of truth for human feedback. This exporter turns
confirmed substantive findings into positive conflict pairs and false-positive
substantive findings into hard negatives. Formal-review feedback is kept in a
separate file because it trains a different task.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib

from evaluate_ui_feedback import finding_index, raw_finding_index, read_report, row_to_dict


DEFAULT_DB = Path("ui_analyses.db")
DEFAULT_OUT_DIR = Path("datasets/ui_feedback_pairs_v1")
SCHEMA_VERSION = "ui_feedback_pair_v0.1"
MOJIBAKE_MARKERS = ("Ãƒ", "Ã„", "Ã…", "Ã‚", "Ã¯Â¿Â½", "ï¿½", "ÄŒ", "Ä", "Å¡", "Å¾")


TYPE_FAMILY_MAP = {
    "material_norm_text_changed": "norm_substance",
    "norm_subject_changed": "scope_or_role",
    "competence_transfer": "institutional_competence",
    "deadline_conflict": "temporal_scope",
    "sanction_changed": "sanction",
    "definition_changed": "definition",
    "hierarchy_conflict": "hierarchy",
}

RULE_FAMILY_KEYWORDS = [
    ("SANCTION", "sanction"),
    ("DEADLINE", "temporal_scope"),
    ("TEMPORAL", "temporal_scope"),
    ("COMPETENCE", "institutional_competence"),
    ("INSTITUTION", "institutional_competence"),
    ("SUBJECT", "scope_or_role"),
    ("ROLE", "scope_or_role"),
    ("MATERIAL", "norm_substance"),
    ("TEXT_CHANGED", "norm_substance"),
    ("DEFINITION", "definition"),
    ("HIERARCH", "hierarchy"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export UI feedback as pair-level training examples.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--analysis-id", action="append", default=[], help="Limit export to one or more analysis IDs.")
    parser.add_argument("--include-uncertain", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--dedupe", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-text-chars", type=int, default=4000)
    return parser.parse_args()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def compact_ws(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def mojibake_score(text: str) -> int:
    return sum(text.count(marker) for marker in MOJIBAKE_MARKERS)


def repair_mojibake(text: str) -> str:
    if not isinstance(text, str) or not text:
        return ""
    if mojibake_score(text) == 0:
        return text
    best = text
    best_score = mojibake_score(text)
    for codec in ("latin1", "cp1252"):
        try:
            candidate = text.encode(codec).decode("utf-8")
        except UnicodeError:
            continue
        candidate_score = mojibake_score(candidate)
        if candidate_score < best_score:
            best = candidate
            best_score = candidate_score
    return best


def stable_hash(*parts: Any, length: int = 16) -> str:
    payload = "\n---\n".join(compact_ws(part) for part in parts)
    return hashlib.sha1(payload.encode("utf-8", errors="ignore")).hexdigest()[:length]


def limit_text(value: Any, max_chars: int) -> str:
    text = compact_ws(repair_mojibake(str(value or "")))
    if max_chars > 0 and len(text) > max_chars:
        return text[:max_chars].rstrip() + "..."
    return text


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def analysis_options(row: dict[str, Any]) -> dict[str, Any]:
    try:
        loaded = json.loads(row.get("analysis_options_json") or "{}")
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def load_snapshot(value: str | None) -> dict[str, Any] | None:
    if not value:
        return None
    try:
        loaded = json.loads(value)
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else None


def merged_finding_index(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = raw_finding_index(report)
    visible = finding_index(report)
    merged = dict(raw)
    merged.update(visible)
    return merged


def conflict_family(finding: dict[str, Any], label: str) -> str:
    if label == "no_conflict":
        return "no_conflict"
    finding_type = compact_ws(finding.get("type")).lower()
    if finding_type in TYPE_FAMILY_MAP:
        return TYPE_FAMILY_MAP[finding_type]
    rule_id = compact_ws(finding.get("rule_id")).upper()
    for keyword, family in RULE_FAMILY_KEYWORDS:
        if keyword in rule_id:
            return family
    return "other"


def conflict_type_public(finding: dict[str, Any], label: str, family: str) -> str:
    if label == "no_conflict":
        return "no_conflict"
    finding_type = compact_ws(finding.get("type")).lower()
    if not finding_type:
        return family
    if "material" in finding_type or "text" in finding_type:
        return "material_text_changed"
    if "deadline" in finding_type or "temporal" in finding_type:
        return "time_or_deadline_changed"
    if "sanction" in finding_type:
        return "sanction_changed"
    if "competence" in finding_type or "institution" in finding_type:
        return "competence_or_institution_changed"
    if "subject" in finding_type or "role" in finding_type or "scope" in finding_type:
        return "scope_or_role_changed"
    if "definition" in finding_type:
        return "definition_changed"
    if "hierarch" in finding_type:
        return "hierarchy_conflict"
    return finding_type


def evidence_slots(finding: dict[str, Any], max_text_chars: int) -> list[dict[str, str]]:
    slots: list[dict[str, str]] = []
    for item in finding.get("slot_diffs") or []:
        if not isinstance(item, dict):
            continue
        slot = limit_text(item.get("slot"), 120)
        if not slot:
            continue
        slots.append(
            {
                "slot": slot,
                "proposal": limit_text(item.get("proposal"), max_text_chars),
                "existing": limit_text(item.get("existing"), max_text_chars),
            }
        )
    return slots[:12]


def feedback_label(verdict: str) -> str | None:
    if verdict == "confirmed":
        return "conflict"
    if verdict == "false_positive":
        return "no_conflict"
    if verdict == "uncertain":
        return "needs_human_review"
    return None


def is_substantive_finding(finding: dict[str, Any], feedback_kind: str) -> bool:
    if feedback_kind == "substantive":
        return True
    if finding.get("kind") == "substantive":
        return True
    return bool(finding.get("pair_model_assessment"))


def pair_row(
    *,
    analysis: dict[str, Any],
    feedback: dict[str, Any],
    finding: dict[str, Any],
    label: str,
    max_text_chars: int,
) -> dict[str, Any]:
    proposal_text = limit_text(finding.get("proposal_quote"), max_text_chars)
    existing_text = limit_text(finding.get("existing_quote"), max_text_chars)
    family = conflict_family(finding, label)
    pair_id = "uifb_" + stable_hash(
        analysis.get("id"),
        feedback.get("finding_id"),
        label,
        proposal_text,
        existing_text,
    )
    options = analysis_options(analysis)
    return {
        "pair_id": pair_id,
        "schema_version": SCHEMA_VERSION,
        "source": "ui_feedback",
        "label": label,
        "review_status": "confirmed" if label in {"conflict", "no_conflict"} else "needs_human_review",
        "proposal_text": proposal_text,
        "existing_text": existing_text,
        "conflict_family": family,
        "conflict_type_public": conflict_type_public(finding, label, family),
        "legal_area_public": compact_ws(finding.get("legal_area_public")) or "unknown",
        "evidence_slots": evidence_slots(finding, max_text_chars),
        "analysis": {
            "analysis_id": analysis.get("id") or "",
            "title": analysis.get("title") or "",
            "filename": analysis.get("filename") or "",
            "algorithm_version": analysis.get("algorithm_version") or "",
            "prompt_version": analysis.get("prompt_version") or "",
            "llm_enabled": bool(analysis.get("llm_enabled") or False),
            "document_type": options.get("document_type") or "",
        },
        "finding": {
            "finding_id": feedback.get("finding_id") or finding.get("id") or "",
            "ui_bucket": finding.get("ui_bucket") or "",
            "status": finding.get("status") or "",
            "severity": finding.get("severity") or "",
            "type": finding.get("type") or "",
            "rule_id": finding.get("rule_id") or "",
            "proposal_article": finding.get("proposal_article") or "",
            "existing_doc_id": finding.get("existing_doc_id") or "",
            "existing_article": finding.get("existing_article") or "",
            "rank": finding.get("rank"),
            "source_similarity": finding.get("source_similarity"),
            "retrieval_score": finding.get("score"),
            "doc_prior_score": finding.get("doc_prior_score"),
            "match_scope": finding.get("match_scope") or "",
        },
        "algorithm_assessment": finding.get("algorithm_assessment") or {},
        "pair_model_assessment": finding.get("pair_model_assessment") or {},
        "llm_assessment": finding.get("llm_assessment") or {},
        "human_feedback": {
            "verdict": feedback.get("verdict") or "",
            "note": feedback.get("note") or "",
            "created_at": feedback.get("created_at") or "",
            "updated_at": feedback.get("updated_at") or "",
        },
        "text_pair_hash": stable_hash(proposal_text, existing_text, length=24),
        "text_stats": {
            "proposal_chars": len(proposal_text),
            "existing_chars": len(existing_text),
        },
    }


def formal_row(analysis: dict[str, Any], feedback: dict[str, Any], finding: dict[str, Any]) -> dict[str, Any]:
    options = analysis_options(analysis)
    return {
        "id": "uiff_" + stable_hash(analysis.get("id"), feedback.get("finding_id"), feedback.get("verdict")),
        "schema_version": "ui_feedback_formal_v0.1",
        "source": "ui_feedback",
        "analysis_id": analysis.get("id") or "",
        "title": analysis.get("title") or "",
        "filename": analysis.get("filename") or "",
        "algorithm_version": analysis.get("algorithm_version") or "",
        "document_type": options.get("document_type") or "",
        "finding_id": feedback.get("finding_id") or finding.get("id") or "",
        "verdict": feedback.get("verdict") or "",
        "note": feedback.get("note") or "",
        "type": finding.get("type") or "",
        "rule_id": finding.get("rule_id") or "",
        "status": finding.get("status") or "",
        "severity": finding.get("severity") or "",
        "proposal_article": finding.get("proposal_article") or "",
        "reason": finding.get("reason") or "",
        "proposal_quote": finding.get("proposal_quote") or "",
        "existing_quote": finding.get("existing_quote") or "",
        "updated_at": feedback.get("updated_at") or "",
    }


def export(args: argparse.Namespace) -> dict[str, Any]:
    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    analysis_filter = set(args.analysis_id or [])

    analyses: dict[str, dict[str, Any]] = {}
    for row in con.execute("SELECT * FROM analyses ORDER BY updated_at"):
        item = row_to_dict(row)
        if analysis_filter and item["id"] not in analysis_filter:
            continue
        analyses[item["id"]] = item

    feedback_rows: list[dict[str, Any]] = []
    for row in con.execute("SELECT * FROM feedback ORDER BY updated_at"):
        item = row_to_dict(row)
        if analysis_filter and item["analysis_id"] not in analysis_filter:
            continue
        feedback_rows.append(item)

    indexes: dict[str, dict[str, dict[str, Any]]] = {}
    missing_reports = []
    for analysis_id, analysis in analyses.items():
        report = read_report(analysis)
        if not report:
            missing_reports.append(analysis_id)
            continue
        indexes[analysis_id] = merged_finding_index(report)

    pairs: list[dict[str, Any]] = []
    positives: list[dict[str, Any]] = []
    hard_negatives: list[dict[str, Any]] = []
    needs_human: list[dict[str, Any]] = []
    formal: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    duplicate_label_conflicts: list[dict[str, Any]] = []
    seen_text_labels: dict[str, str] = {}
    seen_pair_rows: set[tuple[str, str]] = set()

    for feedback in feedback_rows:
        analysis_id = str(feedback.get("analysis_id") or "")
        analysis = analyses.get(analysis_id)
        if not analysis:
            unmatched.append({"reason": "analysis_missing", **feedback})
            continue

        finding = load_snapshot(feedback.get("finding_snapshot_json"))
        if finding:
            finding["match_scope"] = "feedback_snapshot"
        else:
            finding = indexes.get(analysis_id, {}).get(str(feedback.get("finding_id") or ""))
        if not finding:
            unmatched.append({"reason": "finding_missing", **feedback})
            continue

        verdict = str(feedback.get("verdict") or "")
        label = feedback_label(verdict)
        if label is None:
            skipped.append({"reason": "unsupported_verdict", **feedback})
            continue

        feedback_kind = str(feedback.get("finding_kind") or "")
        if not is_substantive_finding(finding, feedback_kind):
            formal.append(formal_row(analysis, feedback, finding))
            continue

        proposal_text = compact_ws(finding.get("proposal_quote"))
        existing_text = compact_ws(finding.get("existing_quote"))
        if not proposal_text or not existing_text:
            skipped.append({"reason": "missing_pair_text", **feedback})
            continue

        row = pair_row(
            analysis=analysis,
            feedback=feedback,
            finding=finding,
            label=label,
            max_text_chars=args.max_text_chars,
        )

        text_key = row["text_pair_hash"]
        dedupe_key = (text_key, label)
        previous_label = seen_text_labels.get(text_key)
        if args.dedupe and previous_label and previous_label != label:
            duplicate_label_conflicts.append(
                {
                    "text_pair_hash": text_key,
                    "previous_label": previous_label,
                    "new_label": label,
                    "pair": row,
                }
            )
            continue
        seen_text_labels[text_key] = label

        if args.dedupe and dedupe_key in seen_pair_rows:
            skipped.append({"reason": "duplicate_pair_label", "pair_id": row["pair_id"], **feedback})
            continue
        seen_pair_rows.add(dedupe_key)

        if label == "needs_human_review":
            if args.include_uncertain:
                needs_human.append(row)
            else:
                skipped.append({"reason": "uncertain_excluded", **feedback})
            continue

        pairs.append(row)
        if label == "conflict":
            positives.append(row)
        elif label == "no_conflict":
            hard_negatives.append(row)

    counters = {
        "pairs": len(pairs),
        "positive_conflicts": len(positives),
        "hard_negatives": len(hard_negatives),
        "needs_human_review": len(needs_human),
        "formal_feedback": len(formal),
        "unmatched_feedback": len(unmatched),
        "skipped": len(skipped),
        "duplicate_label_conflicts": len(duplicate_label_conflicts),
    }
    by_label = Counter(row["label"] for row in pairs)
    by_type = Counter(row["finding"]["type"] or row["finding"]["rule_id"] or "(missing)" for row in pairs)
    by_analysis = Counter(row["analysis"]["analysis_id"] for row in pairs)
    by_pair_bucket = Counter(
        str((row.get("pair_model_assessment") or {}).get("bucket") or "missing")
        for row in pairs
    )

    return {
        "metadata": {
            "schema_version": SCHEMA_VERSION,
            "exported_at": utc_now(),
            "db": str(args.db),
            "analysis_filter": sorted(analysis_filter),
            "dedupe": bool(args.dedupe),
            "include_uncertain": bool(args.include_uncertain),
            "max_text_chars": args.max_text_chars,
            "analyses_considered": len(analyses),
            "feedback_rows_considered": len(feedback_rows),
            "missing_reports": missing_reports,
        },
        "counters": counters,
        "by_label": dict(by_label),
        "by_type": dict(by_type),
        "by_analysis": dict(by_analysis),
        "by_pair_model_bucket": dict(by_pair_bucket),
        "pairs": pairs,
        "positive_conflicts": positives,
        "hard_negatives": hard_negatives,
        "needs_human_review": needs_human,
        "formal_feedback": formal,
        "unmatched_feedback": unmatched,
        "skipped": skipped,
        "duplicate_label_conflicts": duplicate_label_conflicts,
    }


def write_report(path: Path, payload: dict[str, Any]) -> None:
    meta = payload["metadata"]
    counters = payload["counters"]
    lines = [
        "# UI Feedback Dataset Export",
        "",
        f"- exported_at: `{meta['exported_at']}`",
        f"- db: `{meta['db']}`",
        f"- analyses_considered: `{meta['analyses_considered']}`",
        f"- feedback_rows_considered: `{meta['feedback_rows_considered']}`",
        f"- dedupe: `{meta['dedupe']}`",
        f"- include_uncertain: `{meta['include_uncertain']}`",
        "",
        "## Counts",
        "",
        "| Output | Count |",
        "| --- | ---: |",
    ]
    for key, value in counters.items():
        lines.append(f"| `{key}` | {value} |")

    lines.extend(["", "## Labels", "", "| Label | Count |", "| --- | ---: |"])
    for key, value in sorted(payload["by_label"].items()):
        lines.append(f"| `{key}` | {value} |")

    lines.extend(["", "## Types", "", "| Type | Count |", "| --- | ---: |"])
    for key, value in sorted(payload["by_type"].items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{key}` | {value} |")

    lines.extend(["", "## Pair Model Buckets", "", "| Bucket | Count |", "| --- | ---: |"])
    for key, value in sorted(payload["by_pair_model_bucket"].items()):
        lines.append(f"| `{key}` | {value} |")

    if payload["duplicate_label_conflicts"]:
        lines.extend(
            [
                "",
                "## Duplicate Label Conflicts",
                "",
                "Pairs with identical text but conflicting reviewed labels were excluded from training output.",
                f"- count: `{len(payload['duplicate_label_conflicts'])}`",
            ]
        )
    if payload["unmatched_feedback"]:
        lines.extend(["", "## Unmatched Feedback", "", f"- count: `{len(payload['unmatched_feedback'])}`"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_outputs(args: argparse.Namespace, payload: dict[str, Any]) -> None:
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(out_dir / "substantive_pairs.jsonl", payload["pairs"])
    write_jsonl(out_dir / "positive_conflicts.jsonl", payload["positive_conflicts"])
    write_jsonl(out_dir / "hard_negatives.jsonl", payload["hard_negatives"])
    write_jsonl(out_dir / "needs_human_review.jsonl", payload["needs_human_review"])
    write_jsonl(out_dir / "formal_feedback.jsonl", payload["formal_feedback"])
    write_json(out_dir / "unmatched_feedback.json", payload["unmatched_feedback"])
    write_json(out_dir / "skipped.json", payload["skipped"])
    write_json(out_dir / "duplicate_label_conflicts.json", payload["duplicate_label_conflicts"])
    manifest = {key: value for key, value in payload.items() if key not in {
        "pairs",
        "positive_conflicts",
        "hard_negatives",
        "needs_human_review",
        "formal_feedback",
        "unmatched_feedback",
        "skipped",
        "duplicate_label_conflicts",
    }}
    manifest["files"] = {
        "substantive_pairs": str(out_dir / "substantive_pairs.jsonl"),
        "positive_conflicts": str(out_dir / "positive_conflicts.jsonl"),
        "hard_negatives": str(out_dir / "hard_negatives.jsonl"),
        "needs_human_review": str(out_dir / "needs_human_review.jsonl"),
        "formal_feedback": str(out_dir / "formal_feedback.jsonl"),
        "unmatched_feedback": str(out_dir / "unmatched_feedback.json"),
        "skipped": str(out_dir / "skipped.json"),
        "duplicate_label_conflicts": str(out_dir / "duplicate_label_conflicts.json"),
        "report": str(out_dir / "EXPORT_REPORT.md"),
    }
    write_json(out_dir / "manifest.json", manifest)
    write_report(out_dir / "EXPORT_REPORT.md", payload)


def main() -> int:
    args = parse_args()
    payload = export(args)
    write_outputs(args, payload)
    print(
        "Exported "
        f"pairs={payload['counters']['pairs']} "
        f"positives={payload['counters']['positive_conflicts']} "
        f"hard_negatives={payload['counters']['hard_negatives']} "
        f"formal={payload['counters']['formal_feedback']} -> {args.out_dir}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
