#!/usr/bin/env python3
"""Measure V2 quality gates for Phase 3 and Phase 5 corpora."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any


PHASE3_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase3")
PHASE5_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase5")
OUT_JSON = Path("quality_gate_report.json")
OUT_MD = Path("QUALITY_GATE_REPORT.md")

CANONICAL_ACTION_TYPES = {
    "",
    "definition",
    "obligation",
    "prohibition",
    "permission",
    "competence",
    "sanction",
    "termination",
    "modification",
    "temporal",
    "legal_effect",
    "exception",
    "procedure",
    "other",
}
CANONICAL_MODALITIES = {
    "unspecified",
    "specified",
    "mandatory",
    "permitted",
    "prohibited",
    "competence",
    "definition",
    "sanction",
    "termination",
    "conditional",
}
CANONICAL_POLARITIES = CANONICAL_ACTION_TYPES
CANONICAL_ENTITY_TYPES = {
    "OTHER",
    "ORGANIZATION",
    "PERSON",
    "DOCUMENT",
    "LEGAL_ACT",
    "TIME",
    "MIXED",
    "PROCEDURE",
    "MONEY",
    "LOCATION",
    "LEGAL_CONCEPT",
    "ACTION",
    "CONTRACT",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate quality gates for Phase 3 and Phase 5.")
    parser.add_argument("--phase3-root", type=Path, default=PHASE3_ROOT)
    parser.add_argument("--phase5-root", type=Path, default=PHASE5_ROOT)
    parser.add_argument("--out-json", type=Path, default=OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=OUT_MD)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(count: int, total: int) -> float:
    return round((count * 100 / total), 4) if total else 0.0


def status(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def scan_phase3(root: Path) -> dict[str, Any]:
    files = list(root.rglob("*_phase3.json"))
    counters: Counter[str] = Counter()
    values: dict[str, Counter[str]] = {
        "action_type": Counter(),
        "modality": Counter(),
        "norm_polarity": Counter(),
        "entity_type": Counter(),
    }
    bad_files: list[str] = []
    samples: dict[str, list[dict[str, Any]]] = {
        "object_normalized_empty": [],
        "generic_institution_unresolved": [],
        "noncanonical": [],
    }

    for path in files:
        counters["files"] += 1
        try:
            data = read_json(path)
        except Exception:
            bad_files.append(str(path))
            counters["invalid_json_files"] += 1
            continue
        if not isinstance(data, list):
            bad_files.append(str(path))
            counters["non_list_files"] += 1
            continue
        for assertion in data:
            if not isinstance(assertion, dict):
                counters["invalid_assertion_items"] += 1
                continue
            counters["assertions"] += 1
            action = assertion.get("action") if isinstance(assertion.get("action"), dict) else {}
            subject = assertion.get("subject") if isinstance(assertion.get("subject"), dict) else {}
            obj = assertion.get("object") if isinstance(assertion.get("object"), dict) else {}
            values["action_type"][str(action.get("action_type", ""))] += 1
            values["modality"][str(action.get("modality", ""))] += 1
            values["norm_polarity"][str(assertion.get("norm_polarity", ""))] += 1
            values["entity_type"][str(subject.get("entity_type", ""))] += 1

            if not obj.get("normalized"):
                counters["object_normalized_empty"] += 1
                sample(samples["object_normalized_empty"], path, assertion)
            for flag in (assertion.get("phase3") or {}).get("quality_flags") or []:
                counters[f"flag:{flag}"] += 1
                if flag == "generic_institution_unresolved":
                    sample(samples["generic_institution_unresolved"], path, assertion)
            if action.get("action_type", "") not in CANONICAL_ACTION_TYPES:
                counters["noncanonical_action_type"] += 1
                sample(samples["noncanonical"], path, assertion)
            if action.get("modality", "") not in CANONICAL_MODALITIES:
                counters["noncanonical_modality"] += 1
                sample(samples["noncanonical"], path, assertion)
            if assertion.get("norm_polarity", "") not in CANONICAL_POLARITIES:
                counters["noncanonical_norm_polarity"] += 1
                sample(samples["noncanonical"], path, assertion)
            if subject.get("entity_type", "") not in CANONICAL_ENTITY_TYPES:
                counters["noncanonical_entity_type"] += 1
                sample(samples["noncanonical"], path, assertion)

    total = counters["assertions"]
    gates = {
        "complete_files": counters["files"] == 7053 and counters["invalid_json_files"] == 0 and counters["non_list_files"] == 0,
        "canonical_discrete_values": (
            counters["noncanonical_action_type"]
            + counters["noncanonical_modality"]
            + counters["noncanonical_norm_polarity"]
            + counters["noncanonical_entity_type"]
        )
        == 0,
        "object_normalized_empty_under_1pct": pct(counters["object_normalized_empty"], total) < 1.0,
        "generic_institution_under_2pct": pct(counters["flag:generic_institution_unresolved"], total) < 2.0,
    }
    return {
        "root": str(root),
        "counters": dict(counters),
        "percentages": {
            "object_normalized_empty": pct(counters["object_normalized_empty"], total),
            "generic_institution_unresolved": pct(counters["flag:generic_institution_unresolved"], total),
        },
        "values": {name: counter.most_common(50) for name, counter in values.items()},
        "gates": {name: status(ok) for name, ok in gates.items()},
        "samples": samples,
        "bad_files": bad_files[:50],
    }


def scan_phase5(root: Path) -> dict[str, Any]:
    files = list(root.rglob("*_phase5.json"))
    counters: Counter[str] = Counter()
    samples: dict[str, list[dict[str, Any]]] = {
        "missing_required_phase5": [],
        "unmapped": [],
    }
    bad_files: list[str] = []

    for path in files:
        counters["files"] += 1
        try:
            data = read_json(path)
        except Exception:
            counters["invalid_json_files"] += 1
            bad_files.append(str(path))
            continue
        if not isinstance(data, list):
            counters["non_list_files"] += 1
            bad_files.append(str(path))
            continue
        for assertion in data:
            if not isinstance(assertion, dict):
                counters["invalid_assertion_items"] += 1
                continue
            counters["assertions"] += 1
            for field in ("document_metadata", "validity", "source_span", "phase5", "normalized_slots"):
                if field not in assertion:
                    counters[f"missing:{field}"] += 1
                    sample(samples["missing_required_phase5"], path, assertion)
            meta = assertion.get("document_metadata") if isinstance(assertion.get("document_metadata"), dict) else {}
            validity = assertion.get("validity") if isinstance(assertion.get("validity"), dict) else {}
            if meta.get("status") != "active":
                counters["metadata_status_not_active"] += 1
            if meta.get("valid_to") is not None:
                counters["metadata_valid_to_not_null"] += 1
            if validity.get("valid_to") is not None:
                counters["validity_valid_to_not_null"] += 1

            if assertion.get("legal_area_ids"):
                counters["with_legal_area_ids"] += 1
            scope = assertion.get("scope") if isinstance(assertion.get("scope"), dict) else {}
            subject = assertion.get("subject") if isinstance(assertion.get("subject"), dict) else {}
            sanction = assertion.get("sanction") if isinstance(assertion.get("sanction"), dict) else {}
            if subject.get("legal_role_id"):
                counters["with_role_id"] += 1
            if scope.get("institution_ids"):
                counters["with_institution_ids"] += 1
            if scope.get("procedure_id"):
                counters["with_procedure_id"] += 1
            if scope.get("person_ids"):
                counters["with_person_ids"] += 1
            if scope.get("territory_id"):
                counters["with_territory_id"] += 1
            if sanction.get("canonical_type_id"):
                counters["with_sanction_type_id"] += 1
            for flag in (assertion.get("phase5") or {}).get("quality_flags") or []:
                counters[f"flag:{flag}"] += 1
                if str(flag).startswith("unmapped"):
                    sample(samples["unmapped"], path, assertion)

    total = counters["assertions"]
    gates = {
        "complete_files": counters["files"] == 7053 and counters["invalid_json_files"] == 0 and counters["non_list_files"] == 0,
        "required_phase5_fields_present": not any(k.startswith("missing:") and v for k, v in counters.items()),
        "validity_defaults_ok": counters["metadata_status_not_active"] == 0
        and counters["metadata_valid_to_not_null"] == 0
        and counters["validity_valid_to_not_null"] == 0,
        "legal_area_id_coverage_over_90pct": pct(counters["with_legal_area_ids"], total) >= 90.0,
        "institution_id_coverage_over_20pct": pct(counters["with_institution_ids"], total) >= 20.0,
    }
    return {
        "root": str(root),
        "counters": dict(counters),
        "percentages": {
            "legal_area_id_coverage": pct(counters["with_legal_area_ids"], total),
            "role_id_coverage": pct(counters["with_role_id"], total),
            "institution_id_coverage": pct(counters["with_institution_ids"], total),
            "procedure_id_coverage": pct(counters["with_procedure_id"], total),
            "person_id_coverage": pct(counters["with_person_ids"], total),
            "territory_id_coverage": pct(counters["with_territory_id"], total),
            "sanction_type_id_coverage": pct(counters["with_sanction_type_id"], total),
        },
        "gates": {name: status(ok) for name, ok in gates.items()},
        "samples": samples,
        "bad_files": bad_files[:50],
    }


def sample(bucket: list[dict[str, Any]], path: Path, assertion: dict[str, Any], limit: int = 50) -> None:
    if len(bucket) >= limit:
        return
    bucket.append(
        {
            "path": str(path),
            "assertion_id": assertion.get("id", ""),
            "article_num": assertion.get("article_num", ""),
            "source_text": str(assertion.get("source_text", ""))[:500],
        }
    )


def md_table(rows: list[list[Any]], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in row) + " |")
    return "\n".join(out)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = ["# Quality Gate Report", "", f"Generated: `{report['generated_at']}`", ""]
    for phase in ("phase3", "phase5"):
        data = report[phase]
        lines.extend([f"## {phase.upper()}", ""])
        lines.append(md_table([[k, v] for k, v in data["gates"].items()], ["Gate", "Status"]))
        lines.extend(["", "### Percentages", ""])
        lines.append(md_table([[k, v] for k, v in data["percentages"].items()], ["Metric", "Percent"]))
        lines.extend(["", "### Top Counters", ""])
        counters = sorted(data["counters"].items(), key=lambda item: (-item[1], item[0]))[:30]
        lines.append(md_table([[k, v] for k, v in counters], ["Counter", "Count"]))
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "phase3": scan_phase3(args.phase3_root),
        "phase5": scan_phase5(args.phase5_root),
    }
    write_json(args.out_json, report)
    write_markdown(args.out_md, report)
    print(f"Wrote {args.out_json}")
    print(f"Wrote {args.out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
