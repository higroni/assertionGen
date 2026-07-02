#!/usr/bin/env python3
"""Export a public-safe pair dataset for Hugging Face publication.

The internal training corpus contains useful text pairs, labels and review
signals, but also local paths, internal source ids and some historical mojibake.
This script creates a smaller public schema that keeps the benchmark value while
removing private implementation details.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_DATASET_DIR = Path("datasets/legal_conflicts_v1")
DEFAULT_OUT_DIR = Path("public_artifacts/serbian_legal_conflict_pairs_v0_1")
SPLITS = ("train", "dev", "test")

PRIVATE_PATTERNS = [
    re.compile(r"[A-Za-z]:\\"),
    re.compile(r"\\\\"),
    re.compile(r"\bzakoni_txt\\", re.I),
    re.compile(r"\.codex", re.I),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bOPENAI_API_KEY\b", re.I),
]
MOJIBAKE_MARKERS = ("Ã", "Ä", "Å", "Â", "ï¿½", "�")

FAMILY_MAP = {
    "temporal": "temporal_scope",
    "time": "temporal_scope",
    "deadline": "temporal_scope",
    "scope": "scope_or_role",
    "role": "scope_or_role",
    "institution": "institutional_competence",
    "competence": "institutional_competence",
    "procedural": "procedure",
    "procedure": "procedure",
    "sanction": "sanction",
    "hierarchical": "hierarchy",
    "hierarchy": "hierarchy",
    "definition": "definition",
    "definitional": "definition",
    "polarity": "norm_polarity",
    "normative": "norm_substance",
    "implementation": "implementation_or_transition",
    "interpretive": "interpretation",
    "reference": "legal_reference",
}

TYPE_KEYWORD_MAP = [
    ("sanction", "sanction"),
    ("kazn", "sanction"),
    ("deadline", "temporal_scope"),
    ("time", "temporal_scope"),
    ("temporal", "temporal_scope"),
    ("competence", "institutional_competence"),
    ("institution", "institutional_competence"),
    ("jurisdiction", "institutional_competence"),
    ("procedure", "procedure"),
    ("hearing", "procedure"),
    ("scope", "scope_or_role"),
    ("role", "scope_or_role"),
    ("territory", "territorial_scope"),
    ("definition", "definition"),
    ("reference", "legal_reference"),
    ("hierarch", "hierarchy"),
    ("superior", "hierarchy"),
    ("permission", "norm_polarity"),
    ("prohibition", "norm_polarity"),
    ("obligation", "norm_polarity"),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def stable_hash(*parts: str, length: int = 16) -> str:
    payload = "\n---\n".join(str(part or "") for part in parts)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:length]


def compact_ws(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def mojibake_score(text: str) -> int:
    return sum(text.count(marker) for marker in MOJIBAKE_MARKERS)


def repair_mojibake(text: str) -> str:
    """Repair common UTF-8-as-Latin-1/CP1252 mojibake without touching clean text."""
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


def scrub_text(value: Any, *, max_chars: int) -> str:
    text = compact_ws(repair_mojibake(str(value or "")))
    text = re.sub(r"[A-Za-z]:\\[^\s]+", "[LOCAL_PATH_REMOVED]", text)
    text = re.sub(r"\\\\[^\s]+", "[LOCAL_PATH_REMOVED]", text)
    text = re.sub(r"\bsk-[A-Za-z0-9_\-]{12,}", "[SECRET_REMOVED]", text)
    if max_chars > 0 and len(text) > max_chars:
        return text[:max_chars].rstrip() + "..."
    return text


def public_family(row: dict[str, Any]) -> str:
    if row.get("label") == "no_conflict":
        return "no_conflict"
    category = compact_ws(row.get("expected_category")).lower()
    if category in FAMILY_MAP:
        return FAMILY_MAP[category]
    conflict_type = compact_ws(row.get("expected_conflict_type")).lower()
    for keyword, family in TYPE_KEYWORD_MAP:
        if keyword in conflict_type:
            return family
    return category or "other"


def public_conflict_type(row: dict[str, Any], family: str) -> str:
    if row.get("label") == "no_conflict":
        return "no_conflict"
    value = compact_ws(row.get("expected_conflict_type")).lower()
    if not value:
        return family
    if "sanction" in value or "kazn" in value:
        return "sanction_changed"
    if "deadline" in value or "time" in value or "temporal" in value:
        return "time_or_deadline_changed"
    if "competence" in value or "institution" in value or "jurisdiction" in value:
        return "competence_or_institution_changed"
    if "procedure" in value or "hearing" in value:
        return "procedure_changed"
    if "scope" in value or "role" in value or "territory" in value:
        return "scope_changed"
    if "definition" in value:
        return "definition_changed"
    if "reference" in value:
        return "reference_changed"
    if "permission" in value or "prohibition" in value or "obligation" in value:
        return "norm_polarity_changed"
    if "hierarch" in value or "superior" in value:
        return "hierarchy_conflict"
    return family


def public_label_source(row: dict[str, Any]) -> str:
    strength = compact_ws(row.get("label_strength"))
    source_kind = compact_ws(row.get("source_kind")).lower()
    if strength == "manual_gold":
        return "manual_gold"
    if "weak" in strength or "weak" in source_kind:
        return "weak_negative"
    if "real_no_conflict" in source_kind:
        return "reviewed_real_no_conflict"
    if "hard_negative" in source_kind:
        return "reviewed_silver_hard_negative"
    if "positive" in source_kind:
        return "reviewed_silver_positive"
    return strength or "reviewed_silver"


def public_legal_area(value: Any, *, max_chars: int) -> str:
    text = scrub_text(value, max_chars=max_chars).lower()
    return text or "unknown"


def public_slot_diffs(row: dict[str, Any], *, max_chars: int) -> list[dict[str, str]]:
    output: list[dict[str, str]] = []
    for item in row.get("slot_diffs") or []:
        if not isinstance(item, dict):
            continue
        slot = scrub_text(item.get("slot"), max_chars=120)
        if not slot:
            continue
        output.append(
            {
                "slot": slot,
                "proposal": scrub_text(item.get("proposal"), max_chars=max_chars),
                "existing": scrub_text(item.get("existing"), max_chars=max_chars),
            }
        )
    return output[:8]


def export_row(row: dict[str, Any], split: str, dataset_id: str, max_text_chars: int) -> dict[str, Any]:
    proposal_text = scrub_text(row.get("proposal_text"), max_chars=max_text_chars)
    existing_text = scrub_text(row.get("existing_text"), max_chars=max_text_chars)
    family = public_family(row)
    pair_id = "slcp_" + stable_hash(dataset_id, split, row.get("case_id", ""), row.get("text_pair_hash", ""))
    anchor = row.get("anchor") if isinstance(row.get("anchor"), dict) else {}
    doc_hash = stable_hash(anchor.get("doc_id", ""), anchor.get("assertion_uid", ""), length=12)
    return {
        "pair_id": pair_id,
        "schema_version": "public_pair_v0.1",
        "split": split,
        "label": compact_ws(row.get("label")),
        "proposal_text": proposal_text,
        "existing_text": existing_text,
        "conflict_family": family,
        "conflict_type_public": public_conflict_type(row, family),
        "legal_area_public": public_legal_area(row.get("legal_area"), max_chars=120),
        "label_source": public_label_source(row),
        "review_status": compact_ws(row.get("review_status")) or "confirmed",
        "evidence_slots": public_slot_diffs(row, max_chars=260),
        "existing_hierarchy_level": scrub_text(anchor.get("hierarchy_level"), max_chars=40),
        "existing_article_hint": scrub_text(anchor.get("article_num"), max_chars=40),
        "source_document_hash": "doc_" + doc_hash if doc_hash.strip("0") else "",
        "text_stats": {
            "proposal_chars": len(proposal_text),
            "existing_chars": len(existing_text),
        },
    }


def collect_private_hits(value: Any, path: str = "") -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            hits.extend(collect_private_hits(item, f"{path}.{key}" if path else str(key)))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(collect_private_hits(item, f"{path}[{index}]"))
    elif isinstance(value, str):
        for pattern in PRIVATE_PATTERNS:
            if pattern.search(value):
                hits.append({"path": path, "pattern": pattern.pattern, "sample": value[:180]})
    return hits


def validate_public_rows(rows_by_split: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    stats = {
        "rows": 0,
        "labels": collections.Counter(),
        "families": collections.Counter(),
        "label_sources": collections.Counter(),
        "mojibake_rows": 0,
        "private_hits": 0,
    }
    for split, rows in rows_by_split.items():
        for row in rows:
            stats["rows"] += 1
            stats["labels"][row.get("label")] += 1
            stats["families"][row.get("conflict_family")] += 1
            stats["label_sources"][row.get("label_source")] += 1
            pair_id = str(row.get("pair_id"))
            if pair_id in seen_ids:
                issues.append({"severity": "critical", "code": "duplicate_pair_id", "pair_id": pair_id})
            seen_ids.add(pair_id)
            if row.get("split") != split:
                issues.append({"severity": "critical", "code": "split_mismatch", "pair_id": pair_id})
            if row.get("label") not in {"conflict", "no_conflict"}:
                issues.append({"severity": "critical", "code": "bad_label", "pair_id": pair_id})
            if not row.get("proposal_text") or not row.get("existing_text"):
                issues.append({"severity": "critical", "code": "empty_text", "pair_id": pair_id})
            private_hits = collect_private_hits(row)
            if private_hits:
                stats["private_hits"] += len(private_hits)
                issues.append(
                    {
                        "severity": "critical",
                        "code": "private_pattern",
                        "pair_id": pair_id,
                        "hits": private_hits[:5],
                    }
                )
            if mojibake_score(json.dumps(row, ensure_ascii=False)) > 0:
                stats["mojibake_rows"] += 1
                issues.append({"severity": "warning", "code": "possible_mojibake", "pair_id": pair_id})

    return {
        "validated_at": utc_now(),
        "stats": {
            "rows": stats["rows"],
            "labels": dict(stats["labels"]),
            "families": dict(stats["families"]),
            "label_sources": dict(stats["label_sources"]),
            "mojibake_rows": stats["mojibake_rows"],
            "private_hits": stats["private_hits"],
        },
        "issues": issues[:500],
        "issue_count": len(issues),
        "critical_count": sum(1 for issue in issues if issue["severity"] == "critical"),
        "warning_count": sum(1 for issue in issues if issue["severity"] == "warning"),
    }


def write_dataset_card(path: Path, dataset_id: str, report: dict[str, Any]) -> None:
    stats = report["validation"]["stats"]
    lines = [
        "---",
        "language:",
        "- sr",
        "license: other",
        "task_categories:",
        "- text-classification",
        "pretty_name: Serbian Legal Conflict Pairs",
        "---",
        "",
        f"# {dataset_id}",
        "",
        "Public-safe benchmark for pair-level Serbian legal conflict detection.",
        "",
        "Each row contains a proposed legal norm snippet, a reference norm snippet,",
        "a binary label, broad public conflict family, and limited evidence slot data.",
        "The dataset is intended for research, benchmarking and portfolio/demo use; it",
        "is not legal advice and it is not a production-grade legal review system by itself.",
        "",
        "## Files",
        "",
        "- `train.jsonl`",
        "- `dev.jsonl`",
        "- `test.jsonl`",
        "- `manifest.json`",
        "- `validation_report.json`",
        "",
        "## Public Schema",
        "",
        "- `pair_id`: stable public identifier",
        "- `proposal_text`: candidate/proposed norm text",
        "- `existing_text`: existing/reference norm text",
        "- `label`: `conflict` or `no_conflict`",
        "- `conflict_family`: broad public family",
        "- `conflict_type_public`: coarse public type",
        "- `legal_area_public`: broad legal area",
        "- `label_source`: provenance class without internal paths",
        "- `evidence_slots`: limited slot-level differences when available",
        "",
        "## Current Snapshot",
        "",
        f"- rows: {stats['rows']}",
        f"- labels: `{json.dumps(stats['labels'], ensure_ascii=False, sort_keys=True)}`",
        f"- families: `{json.dumps(stats['families'], ensure_ascii=False, sort_keys=True)}`",
        f"- label sources: `{json.dumps(stats['label_sources'], ensure_ascii=False, sort_keys=True)}`",
        f"- critical validation issues: {report['validation']['critical_count']}",
        f"- warnings: {report['validation']['warning_count']}",
        "",
        "## Public/Private Boundary",
        "",
        "This export intentionally excludes local paths, API keys, prompts, full rule-engine",
        "heuristics, full assertion corpus ids, and private UI feedback records.",
        "",
        "## License Note",
        "",
        "License/publication terms should be confirmed before uploading to Hugging Face,",
        "especially because snippets may be derived from official legal texts and",
        "synthetic review examples.",
        "",
        "## Recommended Baselines",
        "",
        "Start with `classla/bcms-bertic` as a compact BCMS cross-encoder over",
        "`proposal_text [SEP] existing_text`. Compare it against a lightweight",
        "TF-IDF/logistic-regression sanity baseline, then run a second pass with",
        "`permitt/galton-modernbertic-large` if GPU/Hugging Face access is ready.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    validation = report["validation"]
    lines = [
        "# Public Dataset Export Report",
        "",
        f"- dataset_id: `{report['dataset_id']}`",
        f"- exported_at: `{report['exported_at']}`",
        f"- source_dataset_dir: `{report['source_dataset_dir']}`",
        f"- out_dir: `{report['out_dir']}`",
        "",
        "## Summary",
        "",
        f"- rows: {validation['stats']['rows']}",
        f"- labels: `{json.dumps(validation['stats']['labels'], ensure_ascii=False, sort_keys=True)}`",
        f"- families: `{json.dumps(validation['stats']['families'], ensure_ascii=False, sort_keys=True)}`",
        f"- label sources: `{json.dumps(validation['stats']['label_sources'], ensure_ascii=False, sort_keys=True)}`",
        f"- critical issues: {validation['critical_count']}",
        f"- warnings: {validation['warning_count']}",
        "",
        "## Splits",
        "",
        "| split | rows | labels |",
        "|---|---:|---|",
    ]
    for split, split_report in report["splits"].items():
        lines.append(
            f"| {split} | {split_report['rows']} | `{json.dumps(split_report['labels'], ensure_ascii=False, sort_keys=True)}` |"
        )
    if validation["issues"]:
        lines.extend(["", "## Validation Issues", ""])
        for issue in validation["issues"][:80]:
            lines.append(f"- **{issue['severity']}** `{issue['code']}` `{issue.get('pair_id', '')}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--dataset-id", default="serbian_legal_conflict_pairs_v0_1")
    parser.add_argument("--max-text-chars", type=int, default=3200)
    parser.add_argument("--fail-on-warning", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    final_dir = args.dataset_dir / "final"
    rows_by_split: dict[str, list[dict[str, Any]]] = {}
    split_reports: dict[str, Any] = {}

    for split in SPLITS:
        source_path = final_dir / f"{split}.jsonl"
        source_rows = read_jsonl(source_path)
        exported = [export_row(row, split, args.dataset_id, args.max_text_chars) for row in source_rows]
        rows_by_split[split] = exported
        split_reports[split] = {
            "rows": len(exported),
            "labels": dict(collections.Counter(row["label"] for row in exported)),
        }

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for split, rows in rows_by_split.items():
        write_jsonl(args.out_dir / f"{split}.jsonl", rows)

    validation = validate_public_rows(rows_by_split)
    manifest = {
        "dataset_id": args.dataset_id,
        "exported_at": utc_now(),
        "source_dataset_dir": str(args.dataset_dir),
        "out_dir": str(args.out_dir),
        "schema_version": "public_pair_v0.1",
        "splits": split_reports,
        "private_fields_removed": [
            "source_file",
            "source location fields",
            "assertion_uid",
            "assertion_id",
            "original_case_id",
            "review.note",
            "internal rule ids",
        ],
    }
    report = {
        **manifest,
        "validation": validation,
    }
    write_json(args.out_dir / "manifest.json", manifest)
    write_json(args.out_dir / "validation_report.json", validation)
    write_json(args.out_dir / "export_report.json", report)
    write_markdown_report(args.out_dir / "PUBLIC_DATASET_EXPORT_REPORT.md", report)
    write_dataset_card(args.out_dir / "README.md", args.dataset_id, report)

    print(json.dumps({"out_dir": str(args.out_dir), "validation": validation}, ensure_ascii=False, indent=2))
    if validation["critical_count"]:
        return 1
    if args.fail_on_warning and validation["warning_count"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
