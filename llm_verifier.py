#!/usr/bin/env python3
"""Prepare and optionally run LLM verification for rule-pipeline candidates."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from evaluate_applicability import row_to_assertion
from evaluate_rule_pipeline import auto_accept_finding, get_assertion_row, loads
from evaluate_sqlite_retrieval import connect, load_cases, retrieve
from generate_assertions import DEFAULT_API_URL, DEFAULT_MODEL, call_openai, load_env_file, parse_model_json
from rule_engine import analyze_pair


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_ENV_FILE = Path(".env")
DEFAULT_OUT_JSON = Path("llm_verifier_tasks.json")
DEFAULT_OUT_MD = Path("LLM_VERIFIER_TASKS.md")
MOJIBAKE_MARKERS = ("Å", "Ä", "Ð", "Â", "Ã", "â€")

SYSTEM_PROMPT = """Ti si pravni verifier za detekciju konflikata izmedju predloga propisa i vazece norme.

Dobijas jedan proposal assertion, jedan existing assertion, rezultat rule engine-a i retrieval metadata.
Vrati iskljucivo validan JSON objekat sa poljima:

{
  "verdict": "conflict | no_conflict | uncertain",
  "conflict_type": "",
  "confidence": 0.0,
  "blocking_reason_if_no_conflict": "",
  "matched_scope": {
    "persons": [],
    "institutions": [],
    "territory": "",
    "time": "",
    "procedure": ""
  },
  "slot_diffs": [],
  "evidence": [
    {
      "proposal_quote": "",
      "existing_quote": "",
      "reason": ""
    }
  ],
  "explanation": ""
}

Pravila:
- Conflict potvrdi samo ako se norme odnose na isti slucaj i slot razlika je stvarna kontradikcija.
- Ako je razlika posledica uslova, izuzetka, drugog postupka, druge teritorije, druge institucije ili drugog vremena, vrati no_conflict.
- Ako iz datih podataka ne mozes pouzdano da zakljucis, vrati uncertain.
- Ne izmisljaj citate, institucije, datume ili pravne razloge.
- Ne potvrdjuj conflict samo zato sto rule engine ima possible_conflict; rule_result je signal, a ne dokaz.
- Ako su procedure, teritorija, institucije ili legal_role nejasni ili ne poklapaju se jasno u citatima, budi konzervativan i vrati no_conflict ili uncertain.
- Sve tekstualne vrednosti u JSON-u pisi na srpskom jeziku latinicom. JSON kljucevi ostaju tacno kako su navedeni.
- Polja explanation, blocking_reason_if_no_conflict, evidence.reason i slot_diffs moraju biti razumljiva sluzbeniku i ne smeju biti na engleskom.
"""


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare/run LLM verifier tasks for rule-pipeline candidates.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--split", choices=["train", "dev", "test"], default="dev")
    parser.add_argument("--dataset", default="synthetic_assertion_pairs")
    parser.add_argument("--from-final-report", type=Path, default=None, help="Load only needs_verifier findings from a final_conflict_report JSON.")
    parser.add_argument("--case-id", action="append", default=[], help="Restrict to one or more evaluation case IDs.")
    parser.add_argument("--rule-id", action="append", default=[], help="Restrict to one or more rule IDs.")
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=5)
    parser.add_argument("--limit", type=int, default=None, help="Limit number of evaluation cases.")
    parser.add_argument("--max-tasks", type=int, default=50, help="Limit verifier task count. Use 0 for all tasks.")
    parser.add_argument("--sample-mode", choices=["first", "stratified"], default="first")
    parser.add_argument("--sample-seed", type=int, default=42)
    parser.add_argument("--include-auto", action="store_true", help="Also send auto-accepted rule findings to verifier.")
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--execute", action="store_true", help="Actually call the API. Default only writes prepared tasks.")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--max-output-tokens", type=int, default=1800)
    parser.add_argument("--min-final-applicability-score", type=float, default=0.7)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    return parser.parse_args()


def compact_text(value: Any, limit: int = 1400) -> str:
    text = " ".join(repair_mojibake_text(str(value or "")).split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def mojibake_score(value: str) -> int:
    return sum(value.count(marker) for marker in MOJIBAKE_MARKERS)


def repair_mojibake_text(value: str) -> str:
    if not value or not any(marker in value for marker in MOJIBAKE_MARKERS):
        return value
    best = value
    best_score = mojibake_score(value)
    for encoding in ("cp1252", "latin1"):
        try:
            candidate = value.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        score = mojibake_score(candidate)
        if score < best_score:
            best = candidate
            best_score = score
    return best


def clean_value(value: Any) -> Any:
    if isinstance(value, str):
        return repair_mojibake_text(value)
    if isinstance(value, list):
        return [clean_value(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_value(item) for key, item in value.items()}
    return value


def first_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def assertion_view(assertion: dict[str, Any]) -> dict[str, Any]:
    scope = first_dict(assertion.get("scope"))
    view = {
        "id": assertion.get("id") or assertion.get("assertion_id"),
        "doc_id": assertion.get("doc_id"),
        "source_text": compact_text(assertion.get("source_text")),
        "subject": assertion.get("subject"),
        "action": assertion.get("action"),
        "object": assertion.get("object"),
        "conditions": assertion.get("conditions") or [],
        "exceptions": assertion.get("exceptions") or [],
        "scope": {
            "persons": scope.get("persons") or [],
            "institutions": scope.get("institutions") or [],
            "institution_ids": scope.get("institution_ids") or [],
            "territory": scope.get("territory") or "",
            "territory_id": scope.get("territory_id") or "",
            "time": scope.get("time") or "",
            "procedure": scope.get("procedure") or "",
            "procedure_id": scope.get("procedure_id") or "",
        },
        "norm_polarity": assertion.get("norm_polarity") or "",
        "hierarchy_level": assertion.get("hierarchy_level") or first_dict(assertion.get("document_metadata")).get("hierarchy_level") or "",
        "temporal": assertion.get("temporal") or {},
        "sanction": assertion.get("sanction") or {},
        "validity": assertion.get("validity") or {},
    }
    return clean_value(view)


def build_user_message(task: dict[str, Any]) -> str:
    payload = {
        "case_id": task["case_id"],
        "candidate": {
            "rank": task["rank"],
            "retrieval_score": task["retrieval_score"],
            "metadata_score": task["metadata_score"],
            "is_gold": task["is_gold"],
        },
        "rule_result": task["rule_result"],
        "proposal_assertion": task["proposal_assertion"],
        "existing_assertion": task["existing_assertion"],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_task(
    db_case: Any,
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    existing: dict[str, Any],
    result: dict[str, Any],
    rank: int,
    accepted: bool,
    decision_reason: str,
) -> dict[str, Any]:
    expected_conflict = db_case["label"] == "conflict"
    gold_id = db_case["gold_existing_assertion_id"]
    is_gold = candidate["assertion_id"] == gold_id
    return {
        "case_id": db_case["case_id"],
        "split": db_case["split"],
        "mutation": db_case["mutation"],
        "expected_case_conflict": expected_conflict,
        "expected_candidate_conflict": bool(expected_conflict and is_gold),
        "gold_existing_assertion_id": gold_id,
        "rank": rank,
        "assertion_uid": candidate["assertion_uid"],
        "assertion_id": candidate["assertion_id"],
        "doc_id": candidate["doc_id"],
        "retrieval_score": candidate["score"],
        "text_score": candidate.get("text_score"),
        "metadata_score": candidate.get("metadata_score"),
        "is_gold": is_gold,
        "auto_accepted": accepted,
        "decision_reason": decision_reason,
        "rule_result": {
            "rule_id": result.get("rule_id"),
            "preliminary_verdict": result.get("preliminary_verdict"),
            "confidence": result.get("confidence"),
            "conflict_type": result.get("conflict_type"),
            "slot_diffs": result.get("slot_diffs", []),
            "reason": result.get("reason", ""),
            "applicability": result.get("applicability", {}),
        },
        "proposal_assertion": assertion_view(proposal),
        "existing_assertion": assertion_view(existing),
    }


def task_from_final_finding(case: dict[str, Any], finding: dict[str, Any], split: str) -> dict[str, Any]:
    source = finding.get("existing_source") or {}
    retrieval = finding.get("retrieval") or {}
    return {
        "case_id": case["case_id"],
        "split": split,
        "mutation": case.get("mutation") or finding.get("mutation") or "",
        "expected_case_conflict": bool(case.get("expected_conflict") or finding.get("expected_case_conflict")),
        "expected_candidate_conflict": bool(finding.get("expected_candidate_conflict")),
        "gold_existing_assertion_id": case.get("gold_existing_assertion_id") or "",
        "rank": int(finding.get("rank") or 0),
        "assertion_uid": source.get("assertion_uid") or "",
        "assertion_id": source.get("assertion_id") or "",
        "doc_id": source.get("doc_id") or "",
        "retrieval_score": retrieval.get("score"),
        "text_score": retrieval.get("text_score"),
        "metadata_score": retrieval.get("metadata_score"),
        "is_gold": bool(finding.get("expected_candidate_conflict")),
        "auto_accepted": bool(finding.get("auto_accepted")),
        "decision_reason": finding.get("final_reason") or finding.get("auto_reason") or "",
        "rule_result": finding.get("rule_result") or {},
        "proposal_assertion": clean_value(finding.get("proposal") or {}),
        "existing_assertion": clean_value(finding.get("existing") or {}),
    }


def collect_tasks_from_final_report(path: Path, args: argparse.Namespace) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    allowed_case_ids = set(args.case_id or [])
    allowed_rule_ids = set(args.rule_id or [])
    tasks: list[dict[str, Any]] = []
    for case in data.get("cases", []):
        if allowed_case_ids and case.get("case_id") not in allowed_case_ids:
            continue
        for finding in case.get("findings", []):
            final_status = finding.get("final_status")
            if final_status != "needs_verifier" and not (args.include_auto and final_status == "conflict"):
                continue
            rule_id = (finding.get("rule_result") or {}).get("rule_id")
            if allowed_rule_ids and rule_id not in allowed_rule_ids:
                continue
            tasks.append(task_from_final_finding(case, finding, args.split))
    return tasks


def collect_tasks(con: Any, args: argparse.Namespace) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    cases = load_cases(con, args.dataset, args.split, args.limit)
    allowed_case_ids = set(args.case_id or [])
    allowed_rule_ids = set(args.rule_id or [])
    for db_case in cases:
        if allowed_case_ids and db_case["case_id"] not in allowed_case_ids:
            continue
        case = loads(db_case["row_json"], {})
        proposal = case.get("proposal_assertion") or {}
        candidates = retrieve(con, proposal, args.top_k)
        for rank, candidate in enumerate(candidates, 1):
            if rank > args.max_rule_rank:
                break
            existing = row_to_assertion(get_assertion_row(con, candidate["assertion_uid"]))
            result = analyze_pair(proposal, existing, args.as_of_date)
            if allowed_rule_ids and result.get("rule_id") not in allowed_rule_ids:
                continue
            accepted, decision_reason = auto_accept_finding(result, rank)
            if result.get("preliminary_verdict") != "possible_conflict":
                continue
            if accepted and not args.include_auto:
                continue
            tasks.append(build_task(db_case, proposal, candidate, existing, result, rank, accepted, decision_reason))
            if args.sample_mode == "first" and args.max_tasks is not None and len(tasks) >= args.max_tasks:
                return tasks
    return tasks


def stratified_sample(tasks: list[dict[str, Any]], max_tasks: int, seed: int) -> list[dict[str, Any]]:
    if len(tasks) <= max_tasks:
        return tasks

    rng = random.Random(seed)
    positives = [task for task in tasks if task["expected_candidate_conflict"]]
    negatives = [task for task in tasks if not task["expected_candidate_conflict"]]
    rng.shuffle(positives)

    selected = positives[:max_tasks]
    selected_keys = {(task["case_id"], task["assertion_uid"], task["rank"]) for task in selected}
    remaining_slots = max_tasks - len(selected)
    if remaining_slots <= 0:
        selected.sort(key=lambda task: (task["mutation"], task["case_id"], task["rank"]))
        return selected

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for task in negatives:
        groups[task["mutation"]].append(task)
    for group in groups.values():
        rng.shuffle(group)

    mutations = sorted(groups)
    while remaining_slots > 0 and any(groups.values()):
        for mutation in mutations:
            if remaining_slots <= 0:
                break
            if not groups[mutation]:
                continue
            task = groups[mutation].pop()
            key = (task["case_id"], task["assertion_uid"], task["rank"])
            if key in selected_keys:
                continue
            selected.append(task)
            selected_keys.add(key)
            remaining_slots -= 1

    selected.sort(key=lambda task: (task["mutation"], not task["expected_candidate_conflict"], task["case_id"], task["rank"]))
    return selected


def select_tasks(tasks: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.max_tasks is None:
        return tasks
    if args.sample_mode == "stratified":
        return stratified_sample(tasks, args.max_tasks, args.sample_seed)
    return tasks[: args.max_tasks]


def call_with_retries(task: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    last_error: BaseException | None = None
    for attempt in range(1, args.max_retries + 1):
        try:
            raw = call_openai(
                api_key=args.api_key,
                api_url=args.api_url,
                model=args.model,
                prompt=SYSTEM_PROMPT,
                user_message=build_user_message(task),
                timeout=args.timeout,
                max_output_tokens=args.max_output_tokens,
            )
            parsed = parse_model_json(raw)
            if not isinstance(parsed, dict):
                raise RuntimeError("Verifier returned non-object JSON.")
            return parsed
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            if attempt < args.max_retries:
                time.sleep(min(30, 2**attempt))
    raise RuntimeError(f"Verifier failed after {args.max_retries} attempts: {last_error}") from last_error


def run_verifier(tasks: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    results = []
    for idx, task in enumerate(tasks, 1):
        print(f"Verifying {idx}/{len(tasks)} {task['case_id']} rank={task['rank']}", flush=True)
        try:
            verifier_result = call_with_retries(task, args)
            error = ""
        except Exception as exc:
            verifier_result = {}
            error = str(exc)
        results.append({"task": task, "verifier_result": verifier_result, "error": error})
    return results


def final_accepts_conflict(item: dict[str, Any], min_applicability_score: float) -> bool:
    result = item.get("verifier_result") or {}
    if str(result.get("verdict") or "").lower() != "conflict":
        return False
    task = item["task"]
    applicability = task.get("rule_result", {}).get("applicability") or {}
    score = float(applicability.get("score") or 0.0)
    if score < min_applicability_score:
        return False
    if applicability.get("blocking_differences"):
        return False
    return True


def summarize_tasks(
    tasks: list[dict[str, Any]],
    results: list[dict[str, Any]] | None = None,
    min_final_applicability_score: float = 0.7,
) -> dict[str, Any]:
    counts = Counter()
    by_mutation: dict[str, Counter[str]] = defaultdict(Counter)
    for task in tasks:
        counts["tasks"] += 1
        counts["auto_accepted"] += int(task["auto_accepted"])
        counts["expected_candidate_conflict"] += int(task["expected_candidate_conflict"])
        counts["expected_candidate_no_conflict"] += int(not task["expected_candidate_conflict"])
        by_mutation[task["mutation"]]["tasks"] += 1
        by_mutation[task["mutation"]]["expected_candidate_conflict"] += int(task["expected_candidate_conflict"])
    summary: dict[str, Any] = {
        "counts": dict(counts),
        "by_mutation": {key: dict(value) for key, value in sorted(by_mutation.items())},
    }
    if results is None:
        return summary

    eval_counts = Counter()
    final_counts = Counter()
    for item in results:
        task = item["task"]
        expected = task["expected_candidate_conflict"]
        verdict = str(item.get("verifier_result", {}).get("verdict") or "").lower()
        predicted = verdict == "conflict"
        uncertain = verdict == "uncertain" or not verdict
        final_predicted = final_accepts_conflict(item, min_final_applicability_score)
        eval_counts["total"] += 1
        eval_counts["errors"] += int(bool(item.get("error")))
        eval_counts["uncertain"] += int(uncertain)
        eval_counts["tp"] += int(expected and predicted)
        eval_counts["fp"] += int((not expected) and predicted)
        eval_counts["tn"] += int((not expected) and (not predicted) and not uncertain)
        eval_counts["fn"] += int(expected and (not predicted))
        final_counts["total"] += 1
        final_counts["tp"] += int(expected and final_predicted)
        final_counts["fp"] += int((not expected) and final_predicted)
        final_counts["tn"] += int((not expected) and not final_predicted)
        final_counts["fn"] += int(expected and not final_predicted)
    summary["verifier_metrics"] = {
        "precision": pct(eval_counts["tp"], eval_counts["tp"] + eval_counts["fp"]),
        "recall": pct(eval_counts["tp"], eval_counts["tp"] + eval_counts["fn"]),
        "specificity": pct(eval_counts["tn"], eval_counts["tn"] + eval_counts["fp"]),
        "uncertain_rate": pct(eval_counts["uncertain"], eval_counts["total"]),
        "errors": eval_counts["errors"],
    }
    summary["verifier_counts"] = dict(eval_counts)
    summary["final_gate"] = {
        "min_applicability_score": min_final_applicability_score,
        "requires_verifier_conflict": True,
        "rejects_blocking_applicability_differences": True,
    }
    summary["final_metrics"] = {
        "precision": pct(final_counts["tp"], final_counts["tp"] + final_counts["fp"]),
        "recall": pct(final_counts["tp"], final_counts["tp"] + final_counts["fn"]),
        "specificity": pct(final_counts["tn"], final_counts["tn"] + final_counts["fp"]),
    }
    summary["final_counts"] = dict(final_counts)
    return summary


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 2) if total else 0.0


def write_outputs(tasks: list[dict[str, Any]], results: list[dict[str, Any]] | None, summary: dict[str, Any], args: argparse.Namespace) -> None:
    payload = {
        "summary": summary,
        "execute": args.execute,
        "model": args.model if args.execute else "",
        "tasks": tasks if results is None else results,
    }
    args.out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# LLM Verifier Tasks",
        "",
        f"- db: `{args.db.resolve()}`",
        f"- split: `{args.split}`",
        f"- execute: `{args.execute}`",
        f"- top_k: `{args.top_k}`",
        f"- max_rule_rank: `{args.max_rule_rank}`",
        f"- sample_mode: `{args.sample_mode}`",
        f"- sample_seed: `{args.sample_seed}`",
        f"- min_final_applicability_score: `{args.min_final_applicability_score}`",
        f"- include_auto: `{args.include_auto}`",
        f"- tasks: `{len(tasks)}`",
        "",
        "## Counts",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for key, value in summary["counts"].items():
        lines.append(f"| {key} | {value} |")
    if summary.get("verifier_metrics"):
        lines.extend(["", "## Verifier Metrics", "", "| Metric | Value |", "| --- | ---: |"])
        for key, value in summary["verifier_metrics"].items():
            lines.append(f"| {key} | {value} |")
    if summary.get("final_metrics"):
        lines.extend(["", "## Final Gate Metrics", "", "| Metric | Value |", "| --- | ---: |"])
        for key, value in summary["final_metrics"].items():
            lines.append(f"| {key} | {value} |")
    lines.extend(["", "## By Mutation", "", "| Mutation | Tasks | Expected Candidate Conflict |", "| --- | ---: | ---: |"])
    for mutation, stats in summary["by_mutation"].items():
        lines.append(f"| {mutation} | {stats.get('tasks', 0)} | {stats.get('expected_candidate_conflict', 0)} |")
    args.out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.max_tasks is not None and args.max_tasks <= 0:
        args.max_tasks = None
    env_values = load_env_file(args.env_file)
    args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url

    if args.execute and not args.api_key:
        print("Set OPENAI_API_KEY or pass --api-key.", file=sys.stderr)
        return 2

    con = None if args.from_final_report else connect(args.db)
    collected_tasks = (
        collect_tasks_from_final_report(args.from_final_report, args)
        if args.from_final_report
        else collect_tasks(con, args)
    )
    tasks = select_tasks(collected_tasks, args)
    results = run_verifier(tasks, args) if args.execute else None
    summary = summarize_tasks(tasks, results, args.min_final_applicability_score)
    summary["collected_task_count"] = len(collected_tasks)
    write_outputs(tasks, results, summary, args)
    mode = "executed" if args.execute else "prepared"
    print(f"Done. {mode} tasks={len(tasks)} -> {args.out_json}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
