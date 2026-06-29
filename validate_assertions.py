#!/usr/bin/env python3
"""Validate and profile generated legal assertion JSON files.

The report is intentionally more than a yes/no schema check. It produces corpus
statistics that are useful for normalization: discrete value distributions,
missing-field rates, unknown values, and candidate dictionaries for roles,
institutions, procedures, legal areas, and other semi-discrete fields.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import generate_assertions as generator


DEFAULT_REPORT_JSON = Path("validation_report.json")
DEFAULT_REPORT_MD = Path("validation_report.md")
DEFAULT_CANDIDATES_JSON = Path("normalization_candidates.json")
DEFAULT_DICTIONARY_JSON = Path("normalization_dictionary.json")
DEFAULT_MINISTRIES_FILE = Path("ministries_dictionary.json")

REQUIRED_TOP_LEVEL = {
    "id",
    "doc_id",
    "article_num",
    "subject",
    "action",
    "object",
    "temporal",
    "conditional",
    "conditions",
    "exceptions",
    "scope",
    "norm_polarity",
    "hierarchy_level",
    "legal_effect",
    "references",
    "sanction",
    "source_text",
    "confidence",
    "legal_areas",
    "source_path",
}

REQUIRED_NESTED = {
    "subject": {"text", "normalized", "entity_type", "legal_role"},
    "action": {"verb", "lemma", "modality", "negation", "action_type"},
    "object": {"text", "normalized"},
    "temporal": {"deadline_text", "deadline_days", "effective_date"},
    "conditional": {"condition_text", "is_conditional"},
    "scope": {"persons", "institutions", "territory", "time", "procedure"},
    "legal_effect": {"creates", "modifies", "terminates", "defines"},
    "references": {"internal", "external"},
    "sanction": {"exists", "text", "amount", "type"},
}

LIST_FIELDS = {
    "conditions",
    "exceptions",
    "legal_areas",
    "scope.persons",
    "scope.institutions",
    "legal_effect.creates",
    "legal_effect.modifies",
    "legal_effect.terminates",
    "legal_effect.defines",
    "references.internal",
    "references.external",
}

DISCRETE_FIELDS = {
    "subject.entity_type": {"PER", "ORG", "LOC", "OTHER", ""},
    "action.modality": {"nije_definisano", "obavezno", "zabranjeno", "dozvoljeno", ""},
    "action.negation": {True, False},
    "action.action_type": {"definicija", "zabrana", "dovoljeno", "obaveza", ""},
    "conditional.is_conditional": {True, False},
    "norm_polarity": {
        "obligation",
        "prohibition",
        "permission",
        "definition",
        "competence",
        "sanction",
        "",
    },
    "hierarchy_level": {"constitution", "law", "bylaw", "decision", "rulebook", ""},
    "sanction.exists": {True, False},
    "sanction.type": {"novcana_kazna", "prekrsaj", "zatvor", "zastitna_mera", "sanction", ""},
}

NORMALIZATION_FIELDS = {
    "subject.legal_role",
    "subject.entity_type",
    "action.modality",
    "action.action_type",
    "norm_polarity",
    "hierarchy_level",
    "scope.persons",
    "scope.institutions",
    "scope.territory",
    "scope.procedure",
    "sanction.type",
    "legal_areas",
}

SERBIAN_TO_CANONICAL = {
    "obaveza": "obligation",
    "zabrana": "prohibition",
    "dovoljeno": "permission",
    "dozvoljeno": "permission",
    "definicija": "definition",
    "nadleznost": "competence",
    "ovlascenje": "competence",
    "sankcija": "sanction",
    "kazna": "sanction",
    "novcana kazna": "novcana_kazna",
    "novcana_kazna": "novcana_kazna",
    "prekršaj": "prekrsaj",
    "prekrsaj": "prekrsaj",
    "zaštitna mera": "zastitna_mera",
    "zastitna mera": "zastitna_mera",
}

MOJIBAKE_MARKERS = ("Å", "Ä", "Ð", "Â", "Ã", "â€")


GENERIC_INSTITUTIONS = {
    "ministarstvo",
    "organ",
    "agencija",
    "komisija",
    "fond",
    "zavod",
    "sud",
    "grad",
    "opstina",
    "op\u0161tina",
}


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


@dataclass
class Issue:
    path: str
    assertion_id: str
    severity: str
    code: str
    message: str


@dataclass
class ValidationState:
    files_scanned: int = 0
    files_valid_json: int = 0
    files_invalid_json: int = 0
    files_non_list: int = 0
    assertions_total: int = 0
    assertions_invalid_type: int = 0
    field_missing: Counter[str] = field(default_factory=Counter)
    field_empty: Counter[str] = field(default_factory=Counter)
    field_type_errors: Counter[str] = field(default_factory=Counter)
    discrete_values: dict[str, Counter[Any]] = field(default_factory=lambda: defaultdict(Counter))
    unknown_discrete_values: dict[str, Counter[Any]] = field(default_factory=lambda: defaultdict(Counter))
    normalization_values: dict[str, Counter[str]] = field(default_factory=lambda: defaultdict(Counter))
    by_top_folder: dict[str, Counter[str]] = field(default_factory=lambda: defaultdict(Counter))
    issue_counts: Counter[str] = field(default_factory=Counter)
    issues: list[Issue] = field(default_factory=list)
    mojibake_files: Counter[str] = field(default_factory=Counter)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate and profile generated assertion JSON files.")
    parser.add_argument("--source-root", type=Path, default=generator.DEFAULT_SOURCE_ROOT)
    parser.add_argument("--target-root", type=Path, default=generator.DEFAULT_TARGET_ROOT)
    parser.add_argument("--top-prefix", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None, help="Limit number of JSON files scanned.")
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--candidates-json", type=Path, default=DEFAULT_CANDIDATES_JSON)
    parser.add_argument("--dictionary-json", type=Path, default=DEFAULT_DICTIONARY_JSON)
    parser.add_argument("--ministries-file", type=Path, default=DEFAULT_MINISTRIES_FILE)
    parser.add_argument("--max-issues", type=int, default=500)
    parser.add_argument("--top-values", type=int, default=50)
    parser.add_argument("--min-candidate-count", type=int, default=2)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_matches(target_file: Path, source_root: Path, target_root: Path, prefixes: list[str]) -> bool:
    if not prefixes:
        return True
    try:
        source_file = source_root / target_file.relative_to(target_root).with_suffix(".txt")
    except ValueError:
        return False
    return source_file.exists() and generator.top_folder_matches(source_file, source_root, prefixes)


def top_folder_for(path: Path, target_root: Path) -> str:
    try:
        relative = path.relative_to(target_root)
    except ValueError:
        return ""
    return relative.parts[0] if relative.parts else ""


def get_path(value: Any, dotted: str) -> Any:
    current = value
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def ascii_fold(value: str) -> str:
    replacements = str.maketrans(
        {
            "č": "c",
            "ć": "c",
            "š": "s",
            "đ": "dj",
            "ž": "z",
            "Č": "c",
            "Ć": "c",
            "Š": "s",
            "Đ": "dj",
            "Ž": "z",
        }
    )
    return value.translate(replacements)


def normalize_token(value: str) -> str:
    folded = ascii_fold(value or "").lower().strip()
    folded = re.sub(r"\s+", " ", folded)
    folded = folded.replace("-", " ").replace("_", " ")
    folded = re.sub(r"[^\w\s]+", "", folded, flags=re.UNICODE)
    folded = re.sub(r"\s+", " ", folded).strip()
    return SERBIAN_TO_CANONICAL.get(folded, folded.replace(" ", "_"))


def is_generic_institution(value: str) -> bool:
    return normalize_token(value) in GENERIC_INSTITUTIONS


def text_has_mojibake(value: Any) -> bool:
    if isinstance(value, str):
        return any(marker in value for marker in MOJIBAKE_MARKERS)
    if isinstance(value, list):
        return any(text_has_mojibake(item) for item in value)
    if isinstance(value, dict):
        return any(text_has_mojibake(item) for item in value.values())
    return False


def iter_values(value: Any) -> Iterable[str]:
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str) and item.strip():
                yield item.strip()
    elif isinstance(value, str) and value.strip():
        yield value.strip()


def add_issue(
    state: ValidationState,
    path: Path,
    assertion: Any,
    severity: str,
    code: str,
    message: str,
    max_issues: int,
) -> None:
    state.issue_counts[code] += 1
    if len(state.issues) >= max_issues:
        return
    assertion_id = ""
    if isinstance(assertion, dict):
        assertion_id = str(assertion.get("id") or assertion.get("doc_id") or "")
    state.issues.append(
        Issue(
            path=str(path),
            assertion_id=assertion_id,
            severity=severity,
            code=code,
            message=message,
        )
    )


def validate_nested_types(state: ValidationState, path: Path, assertion: dict[str, Any], max_issues: int) -> None:
    for field_name in LIST_FIELDS:
        value = get_path(assertion, field_name)
        if value is not None and not isinstance(value, list):
            state.field_type_errors[field_name] += 1
            add_issue(state, path, assertion, "error", "type_error", f"{field_name} should be a list", max_issues)

    bool_fields = ("action.negation", "conditional.is_conditional", "sanction.exists")
    for field_name in bool_fields:
        value = get_path(assertion, field_name)
        if value is not None and not isinstance(value, bool):
            state.field_type_errors[field_name] += 1
            add_issue(state, path, assertion, "error", "type_error", f"{field_name} should be boolean", max_issues)

    confidence = assertion.get("confidence")
    if confidence is not None and not isinstance(confidence, (int, float)):
        state.field_type_errors["confidence"] += 1
        add_issue(state, path, assertion, "warning", "type_error", "confidence should be numeric", max_issues)


def validate_assertion(
    state: ValidationState,
    path: Path,
    target_root: Path,
    assertion: Any,
    max_issues: int,
) -> None:
    if not isinstance(assertion, dict):
        state.assertions_invalid_type += 1
        add_issue(state, path, assertion, "error", "assertion_not_object", "Assertion item is not an object", max_issues)
        return

    state.assertions_total += 1
    state.by_top_folder[top_folder_for(path, target_root)]["assertions"] += 1

    for field_name in REQUIRED_TOP_LEVEL:
        if field_name not in assertion:
            state.field_missing[field_name] += 1
            add_issue(state, path, assertion, "error", "missing_field", f"Missing field: {field_name}", max_issues)
        elif is_empty(assertion[field_name]):
            state.field_empty[field_name] += 1

    for parent, children in REQUIRED_NESTED.items():
        value = assertion.get(parent)
        if not isinstance(value, dict):
            state.field_type_errors[parent] += 1
            add_issue(state, path, assertion, "error", "type_error", f"{parent} should be an object", max_issues)
            continue
        for child in children:
            dotted = f"{parent}.{child}"
            if child not in value:
                state.field_missing[dotted] += 1
                add_issue(state, path, assertion, "error", "missing_field", f"Missing field: {dotted}", max_issues)
            elif is_empty(value[child]):
                state.field_empty[dotted] += 1

    validate_nested_types(state, path, assertion, max_issues)

    for field_name, allowed in DISCRETE_FIELDS.items():
        value = get_path(assertion, field_name)
        if isinstance(value, str):
            value = normalize_token(value) if field_name in {"norm_polarity", "sanction.type"} else value.strip()
        state.discrete_values[field_name][value] += 1
        if value not in allowed:
            state.unknown_discrete_values[field_name][value] += 1
            add_issue(
                state,
                path,
                assertion,
                "warning",
                "unknown_discrete_value",
                f"{field_name} has non-canonical value: {value!r}",
                max_issues,
            )

    for field_name in NORMALIZATION_FIELDS:
        for value in iter_values(get_path(assertion, field_name)):
            state.normalization_values[field_name][value] += 1

    for institution in iter_values(get_path(assertion, "scope.institutions")):
        if is_generic_institution(institution):
            add_issue(
                state,
                path,
                assertion,
                "warning",
                "generic_institution",
                f"scope.institutions contains generic institution: {institution!r}",
                max_issues,
            )

    conditional = assertion.get("conditional") if isinstance(assertion.get("conditional"), dict) else {}
    conditions = assertion.get("conditions")
    if conditional.get("is_conditional") and isinstance(conditions, list) and not conditions:
        add_issue(state, path, assertion, "warning", "conditional_without_conditions", "conditional=true but conditions=[]", max_issues)

    sanction = assertion.get("sanction") if isinstance(assertion.get("sanction"), dict) else {}
    if sanction.get("exists") and not sanction.get("text"):
        add_issue(state, path, assertion, "warning", "sanction_without_text", "sanction.exists=true but text is empty", max_issues)

    if text_has_mojibake(assertion):
        state.mojibake_files[str(path)] += 1
        add_issue(state, path, assertion, "warning", "possible_mojibake", "Text contains mojibake markers", max_issues)


def counter_to_list(counter: Counter[Any], limit: int | None = None) -> list[dict[str, Any]]:
    items = counter.most_common(limit)
    return [{"value": value, "count": count} for value, count in items]


def build_candidates(state: ValidationState, min_count: int, top_values: int) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for field_name, counter in sorted(state.normalization_values.items()):
        canonical_groups: dict[str, Counter[str]] = defaultdict(Counter)
        for raw, count in counter.items():
            if count < min_count:
                continue
            canonical_groups[normalize_token(raw)][raw] += count

        fields[field_name] = [
            {
                "canonical_suggestion": canonical,
                "total_count": sum(variants.values()),
                "variants": counter_to_list(variants, top_values),
            }
            for canonical, variants in sorted(
                canonical_groups.items(),
                key=lambda item: (-sum(item[1].values()), item[0]),
            )
        ][:top_values]
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "canonical_language": "english_codes",
        "ui_language": "sr-Latn",
        "note": "Review these candidates manually before using them as a normalization dictionary.",
        "fields": fields,
    }


def load_or_create_dictionary(path: Path, candidates: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return read_json(path)
    dictionary = {
        "version": 1,
        "canonical_language": "english_codes",
        "ui_language": "sr-Latn",
        "fields": {},
    }
    for field_name, groups in candidates.get("fields", {}).items():
        dictionary["fields"][field_name] = {}
        for group in groups:
            canonical = group["canonical_suggestion"]
            for variant in group.get("variants", []):
                dictionary["fields"][field_name][variant["value"]] = canonical
    write_json(path, dictionary)
    return dictionary


def build_report(state: ValidationState, args: argparse.Namespace, dictionary: dict[str, Any]) -> dict[str, Any]:
    total = max(state.assertions_total, 1)
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "target_root": str(args.target_root),
        "summary": {
            "files_scanned": state.files_scanned,
            "files_valid_json": state.files_valid_json,
            "files_invalid_json": state.files_invalid_json,
            "files_non_list": state.files_non_list,
            "assertions_total": state.assertions_total,
            "assertions_invalid_type": state.assertions_invalid_type,
            "issue_counts": dict(state.issue_counts),
            "dictionary_fields": sorted((dictionary.get("fields") or {}).keys()),
        },
        "missing_fields": counter_to_list(state.field_missing),
        "empty_fields": [
            {"field": field, "count": count, "percent": round(count * 100 / total, 2)}
            for field, count in state.field_empty.most_common()
        ],
        "type_errors": counter_to_list(state.field_type_errors),
        "discrete_values": {
            field: counter_to_list(counter, args.top_values)
            for field, counter in sorted(state.discrete_values.items())
        },
        "unknown_discrete_values": {
            field: counter_to_list(counter, args.top_values)
            for field, counter in sorted(state.unknown_discrete_values.items())
            if counter
        },
        "normalization_top_values": {
            field: counter_to_list(counter, args.top_values)
            for field, counter in sorted(state.normalization_values.items())
        },
        "by_top_folder": {folder: dict(counter) for folder, counter in sorted(state.by_top_folder.items())},
        "possible_mojibake_files": counter_to_list(state.mojibake_files, args.top_values),
        "sample_issues": [issue.__dict__ for issue in state.issues],
    }


def pct(count: int, total: int) -> str:
    if total <= 0:
        return "0.00%"
    return f"{count * 100 / total:.2f}%"


def md_table(rows: list[list[Any]], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(out)


def write_markdown(path: Path, report: dict[str, Any], args: argparse.Namespace) -> None:
    summary = report["summary"]
    lines = [
        "# Assertion Validation Report",
        "",
        f"Generated: `{report['generated_at']}`",
        f"Target root: `{report['target_root']}`",
        "",
        "## Summary",
        "",
        md_table(
            [
                ["Files scanned", summary["files_scanned"]],
                ["Valid JSON files", summary["files_valid_json"]],
                ["Invalid JSON files", summary["files_invalid_json"]],
                ["Non-list JSON files", summary["files_non_list"]],
                ["Assertions", summary["assertions_total"]],
                ["Invalid assertion items", summary["assertions_invalid_type"]],
            ],
            ["Metric", "Value"],
        ),
        "",
        "## Issue Counts",
        "",
    ]

    issue_rows = [[code, count] for code, count in sorted(summary["issue_counts"].items())]
    lines.append(md_table(issue_rows or [["none", 0]], ["Code", "Count"]))

    lines.extend(["", "## Empty Fields", ""])
    empty_rows = [
        [item["field"], item["count"], f"{item['percent']:.2f}%"]
        for item in report["empty_fields"][: args.top_values]
    ]
    lines.append(md_table(empty_rows or [["none", 0, "0.00%"]], ["Field", "Count", "Percent of assertions"]))

    lines.extend(["", "## Unknown Discrete Values", ""])
    unknown_rows: list[list[Any]] = []
    for field_name, values in report["unknown_discrete_values"].items():
        for item in values[:20]:
            unknown_rows.append([field_name, item["value"], item["count"]])
    lines.append(md_table(unknown_rows or [["none", "", 0]], ["Field", "Value", "Count"]))

    lines.extend(["", "## Discrete Value Distributions", ""])
    for field_name, values in report["discrete_values"].items():
        rows = [[item["value"], item["count"], pct(item["count"], summary["assertions_total"])] for item in values[:20]]
        lines.extend([f"### {field_name}", "", md_table(rows, ["Value", "Count", "Percent"]), ""])

    lines.extend(["", "## Normalization Candidates Preview", ""])
    for field_name, values in report["normalization_top_values"].items():
        rows = [[item["value"], item["count"]] for item in values[:20]]
        lines.extend([f"### {field_name}", "", md_table(rows or [["", 0]], ["Value", "Count"]), ""])

    if report["possible_mojibake_files"]:
        lines.extend(["", "## Possible Mojibake", ""])
        rows = [[item["value"], item["count"]] for item in report["possible_mojibake_files"][:20]]
        lines.append(md_table(rows, ["File", "Assertion count"]))

    lines.extend(["", "## Sample Issues", ""])
    issue_rows = [
        [item["severity"], item["code"], item["assertion_id"], item["path"], item["message"]]
        for item in report["sample_issues"][:50]
    ]
    lines.append(md_table(issue_rows or [["", "none", "", "", ""]], ["Severity", "Code", "Assertion", "File", "Message"]))
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    source_root = args.source_root.resolve()
    target_root = args.target_root.resolve()
    state = ValidationState()

    for target_file in sorted(target_root.rglob("*.json")):
        if args.limit is not None and state.files_scanned >= args.limit:
            break
        if not source_matches(target_file, source_root, target_root, args.top_prefix):
            continue

        state.files_scanned += 1
        state.by_top_folder[top_folder_for(target_file, target_root)]["files"] += 1
        try:
            data = read_json(target_file)
            state.files_valid_json += 1
        except Exception as exc:
            state.files_invalid_json += 1
            add_issue(state, target_file, {}, "error", "invalid_json", str(exc), args.max_issues)
            continue

        if not isinstance(data, list):
            state.files_non_list += 1
            add_issue(state, target_file, {}, "error", "file_not_array", "JSON file root is not an array", args.max_issues)
            continue

        for assertion in data:
            validate_assertion(state, target_file, target_root, assertion, args.max_issues)

    candidates = build_candidates(state, args.min_candidate_count, args.top_values)
    dictionary = load_or_create_dictionary(args.dictionary_json, candidates)
    report = build_report(state, args, dictionary)

    write_json(args.report_json, report)
    write_json(args.candidates_json, candidates)
    write_markdown(args.report_md, report, args)

    print(
        "Done. "
        f"files={state.files_scanned}, assertions={state.assertions_total}, "
        f"invalid_json={state.files_invalid_json}, issues={sum(state.issue_counts.values())}",
        flush=True,
    )
    print(f"Report JSON: {args.report_json}", flush=True)
    print(f"Report MD: {args.report_md}", flush=True)
    print(f"Normalization candidates: {args.candidates_json}", flush=True)
    print(f"Normalization dictionary: {args.dictionary_json}", flush=True)
    return 1 if state.files_invalid_json or state.files_non_list else 0


if __name__ == "__main__":
    raise SystemExit(main())
