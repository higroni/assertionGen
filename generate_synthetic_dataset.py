#!/usr/bin/env python3
"""Generate controlled synthetic proposal/existing assertion pairs.

The goal is not to mimic legislative drafting perfectly. The goal is a
measurable dev/test corpus where each pair has a known label and known reason,
so retrieval, applicability filtering, and rule-based conflict detection can be
evaluated before real proposals are available.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable


DEFAULT_INPUT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\zakoni_phase6")
DEFAULT_OUTPUT_DIR = Path("synthetic_dataset_v1")

CONFLICT_MUTATIONS = [
    "permission_to_prohibition",
    "prohibition_to_permission",
    "obligation_to_prohibition",
    "deadline_conflict",
    "competence_transfer",
    "exception_removed",
    "condition_removed",
    "definition_changed",
    "sanction_changed",
]

NEGATIVE_MUTATIONS = [
    "different_territory",
    "different_procedure",
    "different_institution",
    "exception_added",
    "condition_narrowed",
    "expired_existing",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic conflict/no-conflict dataset.")
    parser.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--target-total", type=int, default=2400)
    parser.add_argument("--seed", type=int, default=20260628)
    parser.add_argument("--max-files", type=int, default=None)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def compact(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def first_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def list_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [compact(x) for x in value if isinstance(x, str) and compact(x)]
    if isinstance(value, str) and compact(value):
        return [compact(value)]
    return []


def assertion_has_span(assertion: dict[str, Any]) -> bool:
    span = first_dict(assertion.get("source_span"))
    return span.get("char_start") is not None and span.get("char_end") is not None


def load_assertions(root: Path, max_files: int | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    files = sorted(root.rglob("*_phase6.json"))
    if max_files:
        files = files[:max_files]
    for idx, path in enumerate(files, 1):
        data = read_json(path)
        if not isinstance(data, list):
            continue
        for assertion in data:
            if isinstance(assertion, dict) and assertion_has_span(assertion):
                item = deepcopy(assertion)
                item["_phase6_file"] = str(path)
                rows.append(item)
        if idx % 500 == 0:
            print(f"Loaded {idx}/{len(files)}")
    return rows


def base_proposal(existing: dict[str, Any], mutation: str, index: int) -> dict[str, Any]:
    proposal = deepcopy(existing)
    proposal["id"] = f"SYN_{mutation}_{index:06d}"
    proposal["doc_id"] = f"SYN_PROPOSAL_{mutation}"
    proposal["source_path"] = "synthetic/proposal_assertions.json"
    proposal["source_span"] = {"char_start": None, "char_end": None, "page": None}
    metadata = first_dict(proposal.get("document_metadata"))
    metadata.update(
        {
            "title": f"Sintetički predlog - {mutation}",
            "act_type": "proposal",
            "status": "proposal",
            "valid_to": None,
        }
    )
    proposal["document_metadata"] = metadata
    proposal["synthetic"] = {"is_synthetic": True, "mutation": mutation, "base_assertion_id": existing.get("id")}
    return proposal


def set_polarity(assertion: dict[str, Any], polarity: str, action_type: str, modality: str) -> None:
    assertion["norm_polarity"] = polarity
    action = first_dict(assertion.get("action"))
    action["action_type"] = action_type
    action["modality"] = modality
    if polarity == "prohibition":
        action["negation"] = True
    assertion["action"] = action


def subject_text(assertion: dict[str, Any]) -> str:
    subject = first_dict(assertion.get("subject"))
    return compact(subject.get("text") or "adresat norme")


def object_text(assertion: dict[str, Any]) -> str:
    obj = first_dict(assertion.get("object"))
    return compact(obj.get("text") or obj.get("normalized") or "radnju iz postojeće norme")


def make_source(assertion: dict[str, Any], template: str) -> None:
    assertion["source_text"] = template.format(subject=subject_text(assertion), object=object_text(assertion))


def mutate_permission_to_prohibition(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if existing.get("norm_polarity") != "permission":
        return None
    proposal = base_proposal(existing, "permission_to_prohibition", idx)
    set_polarity(proposal, "prohibition", "prohibition", "prohibited")
    make_source(proposal, "{subject} ne sme da {object}.")
    return proposal


def mutate_prohibition_to_permission(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if existing.get("norm_polarity") != "prohibition":
        return None
    proposal = base_proposal(existing, "prohibition_to_permission", idx)
    set_polarity(proposal, "permission", "permission", "permitted")
    make_source(proposal, "{subject} može da {object}.")
    return proposal


def mutate_obligation_to_prohibition(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if existing.get("norm_polarity") != "obligation":
        return None
    proposal = base_proposal(existing, "obligation_to_prohibition", idx)
    set_polarity(proposal, "prohibition", "prohibition", "prohibited")
    make_source(proposal, "{subject} ne sme da izvrši obavezu: {object}.")
    return proposal


def find_deadline(assertion: dict[str, Any]) -> int | None:
    temporal = first_dict(assertion.get("temporal"))
    value = temporal.get("deadline_days")
    if isinstance(value, int) and value > 0:
        return value
    text = compact(assertion.get("source_text"))
    match = re.search(r"\b(\d{1,4})\s+dana\b", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def mutate_deadline_conflict(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    days = find_deadline(existing)
    if not days:
        return None
    new_days = days + 15 if days <= 30 else max(1, days - 15)
    proposal = base_proposal(existing, "deadline_conflict", idx)
    temporal = first_dict(proposal.get("temporal"))
    temporal["deadline_days"] = new_days
    temporal["deadline_text"] = f"u roku od {new_days} dana"
    proposal["temporal"] = temporal
    proposal["source_text"] = re.sub(r"\b\d{1,4}\s+dana\b", f"{new_days} dana", compact(existing.get("source_text")), count=1)
    if proposal["source_text"] == compact(existing.get("source_text")):
        make_source(proposal, "{subject} izvršava radnju u roku od " + str(new_days) + " dana: {object}.")
    return proposal


def mutate_competence_transfer(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    scope = first_dict(existing.get("scope"))
    if not list_values(scope.get("institutions")) and not list_values(scope.get("institution_ids")):
        return None
    proposal = base_proposal(existing, "competence_transfer", idx)
    scope = first_dict(proposal.get("scope"))
    current = set(list_values(scope.get("institution_ids")))
    replacement = ("INST_VLADA_REPUBLIKE_SRBIJE", "Vlada Republike Srbije")
    if "INST_VLADA_REPUBLIKE_SRBIJE" in current:
        replacement = ("INST_NARODNA_SKUPSTINA", "Narodna skupština")
    scope["institution_ids"] = [replacement[0]]
    scope["institutions"] = [replacement[1]]
    proposal["scope"] = scope
    set_polarity(proposal, "competence", "competence", "authorized")
    proposal["source_text"] = f"{replacement[1]} je nadležna za: {object_text(existing)}."
    return proposal


def mutate_exception_removed(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if not list_values(existing.get("exceptions")):
        return None
    proposal = base_proposal(existing, "exception_removed", idx)
    proposal["exceptions"] = []
    proposal["source_text"] = compact(existing.get("source_text")) + " Izuzeci iz postojeće norme se ne primenjuju."
    return proposal


def mutate_condition_removed(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if not list_values(existing.get("conditions")):
        return None
    proposal = base_proposal(existing, "condition_removed", idx)
    proposal["conditions"] = []
    proposal["source_text"] = f"{subject_text(existing)} primenjuje pravilo bez posebnog uslova: {object_text(existing)}."
    return proposal


def mutate_definition_changed(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    if existing.get("norm_polarity") != "definition":
        return None
    proposal = base_proposal(existing, "definition_changed", idx)
    obj = first_dict(proposal.get("object"))
    obj["text"] = compact(obj.get("text") or obj.get("normalized") or "drugačije značenje pojma") + " i dodatni suprotan element"
    obj["normalized"] = compact(obj["text"]).lower()
    proposal["object"] = obj
    make_source(proposal, "{subject} znači {object}.")
    return proposal


def mutate_sanction_changed(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    sanction = first_dict(existing.get("sanction"))
    if not sanction.get("exists") and not compact(sanction.get("text")):
        return None
    proposal = base_proposal(existing, "sanction_changed", idx)
    sanction = first_dict(proposal.get("sanction"))
    sanction["exists"] = True
    sanction["amount"] = "dvostruko veći iznos od postojećeg"
    sanction["text"] = compact(sanction.get("text") or "novčana kazna") + " u dvostruko većem iznosu"
    proposal["sanction"] = sanction
    set_polarity(proposal, "sanction", "sanction", "mandatory")
    proposal["source_text"] = f"Za povredu norme izriče se {sanction['text']}."
    return proposal


def mutate_different_territory(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    existing_scope = first_dict(existing.get("scope"))
    existing_territory = existing_scope.get("territory_id") or existing_scope.get("territory")
    if not existing_territory:
        return None
    proposal = base_proposal(existing, "different_territory", idx)
    scope = first_dict(proposal.get("scope"))
    if existing_scope.get("territory_id") == "TERR_APV_SYNTHETIC":
        scope["territory"] = "Republika Srbija"
        scope["territory_id"] = "TERR_RS"
    else:
        scope["territory"] = "Autonomna pokrajina Vojvodina"
        scope["territory_id"] = "TERR_APV_SYNTHETIC"
    proposal["scope"] = scope
    proposal["source_text"] = compact(existing.get("source_text")) + " Ovo pravilo se primenjuje samo na teritoriji Autonomne pokrajine Vojvodine."
    return proposal


def mutate_different_procedure(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    existing_scope = first_dict(existing.get("scope"))
    if not (existing_scope.get("procedure_id") or existing_scope.get("procedure")):
        return None
    proposal = base_proposal(existing, "different_procedure", idx)
    scope = first_dict(proposal.get("scope"))
    scope["procedure"] = "poseban sintetički postupak"
    scope["procedure_id"] = "PROC_SYNTHETIC_DIFFERENT"
    proposal["scope"] = scope
    proposal["source_text"] = compact(existing.get("source_text")) + " Ovo pravilo važi samo u posebnom sintetičkom postupku."
    return proposal


def mutate_different_institution(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    existing_scope = first_dict(existing.get("scope"))
    if not list_values(existing_scope.get("institution_ids")) and not list_values(existing_scope.get("institutions")):
        return None
    proposal = base_proposal(existing, "different_institution", idx)
    scope = first_dict(proposal.get("scope"))
    scope["institutions"] = ["Sintetički nezavisni organ"]
    scope["institution_ids"] = ["INST_SYNTHETIC_OTHER"]
    proposal["scope"] = scope
    proposal["source_text"] = "Sintetički nezavisni organ primenjuje posebno pravilo: " + object_text(existing) + "."
    return proposal


def mutate_exception_added(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    proposal = base_proposal(existing, "exception_added", idx)
    proposal["exceptions"] = list_values(proposal.get("exceptions")) + ["osim ako je posebnim zakonom drukčije uređeno"]
    proposal["source_text"] = compact(existing.get("source_text")) + " Izuzetno, pravilo se ne primenjuje ako je posebnim zakonom drukčije uređeno."
    return proposal


def mutate_condition_narrowed(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    proposal = base_proposal(existing, "condition_narrowed", idx)
    proposal["conditions"] = list_values(proposal.get("conditions")) + ["ako se radi o užoj sintetičkoj kategoriji slučajeva"]
    proposal["source_text"] = "Ako se radi o užoj sintetičkoj kategoriji slučajeva, " + compact(existing.get("source_text"))
    return proposal


def mutate_expired_existing(existing: dict[str, Any], idx: int) -> dict[str, Any] | None:
    proposal = base_proposal(existing, "expired_existing", idx)
    proposal["source_text"] = compact(existing.get("source_text")) + " Predlog ponavlja pravilo, ali postojeća norma je označena kao prestala."
    return proposal


CONFLICT_FUNCS: dict[str, Callable[[dict[str, Any], int], dict[str, Any] | None]] = {
    "permission_to_prohibition": mutate_permission_to_prohibition,
    "prohibition_to_permission": mutate_prohibition_to_permission,
    "obligation_to_prohibition": mutate_obligation_to_prohibition,
    "deadline_conflict": mutate_deadline_conflict,
    "competence_transfer": mutate_competence_transfer,
    "exception_removed": mutate_exception_removed,
    "condition_removed": mutate_condition_removed,
    "definition_changed": mutate_definition_changed,
    "sanction_changed": mutate_sanction_changed,
}

NEGATIVE_FUNCS: dict[str, Callable[[dict[str, Any], int], dict[str, Any] | None]] = {
    "different_territory": mutate_different_territory,
    "different_procedure": mutate_different_procedure,
    "different_institution": mutate_different_institution,
    "exception_added": mutate_exception_added,
    "condition_narrowed": mutate_condition_narrowed,
    "expired_existing": mutate_expired_existing,
}


def make_case(existing: dict[str, Any], proposal: dict[str, Any], label: str, mutation: str, idx: int) -> dict[str, Any]:
    existing_copy = deepcopy(existing)
    if mutation == "expired_existing":
        validity = first_dict(existing_copy.get("validity"))
        validity["valid_to"] = "2020-01-01"
        existing_copy["validity"] = validity
        metadata = first_dict(existing_copy.get("document_metadata"))
        metadata["valid_to"] = "2020-01-01"
        metadata["status"] = "inactive"
        existing_copy["document_metadata"] = metadata
    existing_copy.pop("_phase6_file", None)
    proposal.pop("_phase6_file", None)
    conflict_type = mutation if label == "conflict" else ""
    return {
        "case_id": f"SYNCASE_{idx:06d}",
        "proposal_assertion": proposal,
        "existing_assertion": existing_copy,
        "label": label,
        "conflict_type": conflict_type,
        "mutation": mutation,
        "gold_reason": gold_reason(label, mutation),
        "applicability_gold": applicability_gold(label, mutation),
        "retrieval_gold": {
            "must_retrieve_existing_assertion_id": existing_copy.get("id"),
            "base_doc_id": existing_copy.get("doc_id"),
        },
    }


def gold_reason(label: str, mutation: str) -> str:
    if label == "conflict":
        return {
            "permission_to_prohibition": "Predlog zabranjuje radnju koju postojeća norma dozvoljava za isti slučaj.",
            "prohibition_to_permission": "Predlog dozvoljava radnju koju postojeća norma zabranjuje za isti slučaj.",
            "obligation_to_prohibition": "Predlog zabranjuje izvršenje postojeće obaveze.",
            "deadline_conflict": "Predlog menja rok za istu obavezu/postupak.",
            "competence_transfer": "Predlog premešta nadležnost na drugi organ.",
            "exception_removed": "Predlog uklanja postojeći izuzetak i širi primenu norme.",
            "condition_removed": "Predlog uklanja uslov i širi primenu norme.",
            "definition_changed": "Predlog menja definiciju istog pojma.",
            "sanction_changed": "Predlog menja sankciju za isti prekršaj/povredu.",
        }.get(mutation, "Sintetički pozitivan konflikt.")
    return {
        "different_territory": "Norme se odnose na različitu teritoriju.",
        "different_procedure": "Norme se odnose na različit postupak.",
        "different_institution": "Norme se odnose na različit organ/instituciju.",
        "exception_added": "Predlog dodaje poseban izuzetak, pa razlika ne mora biti konflikt.",
        "condition_narrowed": "Predlog uređuje uži uslovljeni slučaj.",
        "expired_existing": "Postojeća norma nije važeća na as_of_date.",
    }.get(mutation, "Sintetički negativan primer.")


def applicability_gold(label: str, mutation: str) -> dict[str, Any]:
    if label == "conflict":
        return {"same_case": True, "blocking_differences": []}
    blocking = {
        "different_territory": ["territory"],
        "different_procedure": ["procedure"],
        "different_institution": ["institutions"],
        "expired_existing": ["validity"],
    }.get(mutation, [])
    return {"same_case": False if blocking else True, "blocking_differences": blocking}


def generate_cases(assertions: list[dict[str, Any]], target_total: int, rng: random.Random) -> tuple[list[dict[str, Any]], Counter[str]]:
    rng.shuffle(assertions)
    target_per_label = target_total // 2
    cases: list[dict[str, Any]] = []
    stats: Counter[str] = Counter()
    by_label = Counter()
    by_mutation = Counter()
    idx = 1

    mutation_order = CONFLICT_MUTATIONS + NEGATIVE_MUTATIONS
    mutation_offsets = {name: 0 for name in mutation_order}

    while by_label["conflict"] < target_per_label or by_label["no_conflict"] < target_per_label:
        progressed = False
        for mutation in mutation_order:
            label = "conflict" if mutation in CONFLICT_FUNCS else "no_conflict"
            if by_label[label] >= target_per_label:
                continue
            funcs = CONFLICT_FUNCS if label == "conflict" else NEGATIVE_FUNCS
            func = funcs[mutation]
            start = mutation_offsets[mutation]
            for pos in range(start, len(assertions)):
                proposal = func(assertions[pos], idx)
                mutation_offsets[mutation] = pos + 1
                if proposal is None:
                    continue
                case = make_case(assertions[pos], proposal, label, mutation, idx)
                cases.append(case)
                idx += 1
                by_label[label] += 1
                by_mutation[mutation] += 1
                progressed = True
                break
        if not progressed:
            break

    stats.update({f"label:{k}": v for k, v in by_label.items()})
    stats.update({f"mutation:{k}": v for k, v in by_mutation.items()})
    stats["cases"] = len(cases)
    return cases, stats


def split_cases(cases: list[dict[str, Any]], rng: random.Random) -> dict[str, list[dict[str, Any]]]:
    by_mutation: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        by_mutation[case["mutation"]].append(case)
    splits = {"train": [], "dev": [], "test": []}
    for items in by_mutation.values():
        rng.shuffle(items)
        n = len(items)
        train_end = int(n * 0.7)
        dev_end = int(n * 0.85)
        splits["train"].extend(items[:train_end])
        splits["dev"].extend(items[train_end:dev_end])
        splits["test"].extend(items[dev_end:])
    for items in splits.values():
        rng.shuffle(items)
    return splits


def write_report(output_dir: Path, stats: Counter[str], splits: dict[str, list[dict[str, Any]]]) -> None:
    split_stats = {}
    for name, rows in splits.items():
        c = Counter(row["label"] for row in rows)
        c.update(f"mutation:{row['mutation']}" for row in rows)
        split_stats[name] = dict(c)
    write_json(output_dir / "synthetic_dataset_manifest.json", {"stats": dict(stats), "splits": split_stats})
    lines = [
        "# Synthetic Dataset Report",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for name, count in stats.most_common():
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Splits", ""])
    for split, rows in splits.items():
        lines.append(f"### {split}")
        lines.append(f"- total: `{len(rows)}`")
        counts = Counter(row["label"] for row in rows)
        for label, count in counts.items():
            lines.append(f"- {label}: `{count}`")
        lines.append("")
    (output_dir / "SYNTHETIC_DATASET_REPORT.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    rng = random.Random(args.seed)
    assertions = load_assertions(args.input_root, args.max_files)
    print(f"Loaded eligible assertions: {len(assertions)}")
    cases, stats = generate_cases(assertions, args.target_total, rng)
    splits = split_cases(cases, rng)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.output_dir / "all_cases.jsonl", cases)
    for split, rows in splits.items():
        write_jsonl(args.output_dir / f"{split}.jsonl", rows)
    write_report(args.output_dir, stats, splits)
    print(f"Done. cases={len(cases)}, output={args.output_dir}")


if __name__ == "__main__":
    main()
