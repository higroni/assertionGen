#!/usr/bin/env python3
"""Generate UI-ready mutated proposal files with gold labels.

This generator uses the existing SQLite assertion database as the source of
real legal language. It creates proposal .txt files for the UI and a separate
gold-label file describing the controlled mutations.

The first version is deterministic and local: no LLM/API calls are made. LLM can
later be added as an optional paraphrasing layer, but the gold labels should
remain rule/template-controlled.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUTPUT_DIR = Path("synthetic_proposals_v1")
DEFAULT_SEED_DIR = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti_short")


POSITIVE_PLAN = {
    "changed_competent_institution": 5,
    "competence_transfer": 5,
    "deadline_conflict": 5,
    "permission_to_prohibition": 4,
    "obligation_to_prohibition": 4,
    "changed_norm_subject": 4,
    "material_object_changed": 4,
    "exception_removed": 3,
    "condition_removed": 3,
    "definition_changed": 4,
    "sanction_changed": 3,
    "territory_scope_conflict": 2,
    "time_scope_conflict": 2,
    "hierarchy_conflict": 1,
    "wrong_reference": 1,
}

NEGATIVE_PLAN = {
    "different_territory": 5,
    "different_procedure": 5,
    "different_institution": 5,
    "exception_added": 4,
    "condition_narrowed": 4,
    "same_rule_with_explanation": 4,
    "different_legal_domain": 3,
}

RULE_IDS = {
    "changed_competent_institution": "COMPETENCE_TRANSFER_001",
    "competence_transfer": "COMPETENCE_TRANSFER_001",
    "deadline_conflict": "DEADLINE_CONFLICT_001",
    "permission_to_prohibition": "POLARITY_PERMISSION_PROHIBITION_001",
    "obligation_to_prohibition": "POLARITY_OBLIGATION_PROHIBITION_001",
    "changed_norm_subject": "NORM_SUBJECT_CHANGED_001",
    "material_object_changed": "MATERIAL_TEXT_CHANGED_001",
    "exception_removed": "EXCEPTION_REMOVED_001",
    "condition_removed": "CONDITION_REMOVED_001",
    "definition_changed": "DEFINITION_CHANGED_001",
    "sanction_changed": "SANCTION_CHANGED_001",
    "territory_scope_conflict": "MATERIAL_TEXT_CHANGED_001",
    "time_scope_conflict": "DEADLINE_CONFLICT_001",
    "hierarchy_conflict": "MATERIAL_TEXT_CHANGED_001",
    "wrong_reference": "MATERIAL_TEXT_CHANGED_001",
}

EXPLICIT_DEADLINE_RE = re.compile(r"\b((?:u\s+)?roku\s+od\s+)(\d{1,4})(\s+dana\b)", re.IGNORECASE)

OBLIGATION_TO_PROHIBITION_PATTERNS = [
    (re.compile(r"\bdužan\s+je\s+da\b", re.IGNORECASE), "ne sme da", "dužan je da"),
    (re.compile(r"\bdužna\s+je\s+da\b", re.IGNORECASE), "ne sme da", "dužna je da"),
    (re.compile(r"\bdužno\s+je\s+da\b", re.IGNORECASE), "ne sme da", "dužno je da"),
    (re.compile(r"\bdužni\s+su\s+da\b", re.IGNORECASE), "ne smeju da", "dužni su da"),
    (re.compile(r"\bmora\s+da\b", re.IGNORECASE), "ne sme da", "mora da"),
    (re.compile(r"\bmoraju\s+da\b", re.IGNORECASE), "ne smeju da", "moraju da"),
    (re.compile(r"\bobavezan\s+je\s+da\b", re.IGNORECASE), "ne sme da", "obavezan je da"),
    (re.compile(r"\bobavezna\s+je\s+da\b", re.IGNORECASE), "ne sme da", "obavezna je da"),
    (re.compile(r"\bobavezni\s+su\s+da\b", re.IGNORECASE), "ne smeju da", "obavezni su da"),
]


@dataclass
class Mutation:
    article_text: str
    label: str
    mutation_type: str
    conflict_type: str
    rule_id: str
    proposal_span: str
    existing_span: str
    rationale: str
    seed: dict[str, Any]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate mutated proposal .txt files and gold labels.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--seed-dir", type=Path, default=DEFAULT_SEED_DIR)
    parser.add_argument("--positive-files", type=int, default=50)
    parser.add_argument("--negative-files", type=int, default=30)
    parser.add_argument("--mixed-files", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20260630)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--max-source-rows", type=int, default=50000)
    return parser.parse_args()


def compact(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def jloads(value: Any, default: Any) -> Any:
    if value in {None, ""}:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(str(value))
    except json.JSONDecodeError:
        return default


def first_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def list_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [compact(item) for item in value if compact(item)]
    if isinstance(value, str) and compact(value):
        return [compact(value)]
    return []


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_seed_profile(seed_dir: Path) -> dict[str, Any]:
    files = sorted(seed_dir.glob("*.txt")) if seed_dir.exists() else []
    article_counts = []
    lengths = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        lengths.append(len(text))
        article_counts.append(len(re.findall(r"(?im)^\s*(?:Član|Clan)\s+\d+", text)))
    return {
        "seed_dir": str(seed_dir),
        "files": len(files),
        "names": [path.name for path in files],
        "avg_chars": round(sum(lengths) / max(1, len(lengths)), 2),
        "avg_articles": round(sum(article_counts) / max(1, len(article_counts)), 2),
    }


def load_source_rows(db: Path, limit: int) -> list[dict[str, Any]]:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows: list[dict[str, Any]] = []
    query = """
        SELECT assertion_uid, assertion_id, doc_id, article_num, source_path, source_text,
               subject_text, object_text, object_normalized, norm_polarity, action_type,
               hierarchy_level, status, valid_to, legal_area_ids_json, institution_ids_json,
               conditions_json, exceptions_json, filters_json, conflict_slots_json,
               assertion_json, sanction_json, temporal_json
        FROM assertions
        WHERE status = 'active'
          AND length(source_text) BETWEEN 60 AND 900
        LIMIT ?
    """
    for row in con.execute(query, (limit,)):
        item = dict(row)
        assertion_json = jloads(item.get("assertion_json"), {})
        filters = first_dict(assertion_json.get("filters")) or jloads(item.get("filters_json"), {})
        slots = first_dict(assertion_json.get("conflict_slots")) or jloads(item.get("conflict_slots_json"), {})
        item["filters"] = filters
        item["conflict_slots"] = slots
        item["conditions"] = list_values(jloads(item.get("conditions_json"), []))
        item["exceptions"] = list_values(jloads(item.get("exceptions_json"), []))
        item["temporal"] = first_dict(jloads(item.get("temporal_json"), {}))
        item["sanction"] = first_dict(jloads(item.get("sanction_json"), {}))
        item["legal_area_ids"] = list_values(jloads(item.get("legal_area_ids_json"), []))
        item["institution_ids"] = list_values(jloads(item.get("institution_ids_json"), []))
        rows.append(item)
    return rows


def infer_article_num(row: dict[str, Any]) -> str:
    explicit = compact(row.get("article_num"))
    if explicit:
        return explicit
    assertion_id = compact(row.get("assertion_id"))
    parts = assertion_id.rsplit("_", 2)
    if len(parts) == 3 and parts[1]:
        return parts[1]
    return ""


def seed_info(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "assertion_uid": row.get("assertion_uid") or "",
        "assertion_id": row.get("assertion_id") or "",
        "doc_id": row.get("doc_id") or "",
        "article_num": infer_article_num(row),
        "source_path": row.get("source_path") or "",
        "source_text": row.get("source_text") or "",
    }


def subject(row: dict[str, Any]) -> str:
    return compact(row.get("subject_text") or first_dict(row.get("conflict_slots")).get("subject_text") or "adresat norme")


def obj(row: dict[str, Any]) -> str:
    return compact(row.get("object_text") or row.get("object_normalized") or first_dict(row.get("conflict_slots")).get("object_text") or "radnju iz postojece norme")


def source(row: dict[str, Any]) -> str:
    return compact(row.get("source_text"))


def regex_replace(text: str, old: str, new: str) -> tuple[str, bool]:
    old = compact(old)
    if not old:
        return text, False
    pattern = re.compile(re.escape(old), re.IGNORECASE)
    changed, count = pattern.subn(new, text, count=1)
    return changed, bool(count)


def institution_names(row: dict[str, Any]) -> list[str]:
    explicit = explicit_institution_names(row)
    if explicit:
        return explicit
    filters = first_dict(row.get("filters"))
    names = list_values(filters.get("institutions"))
    generic_markers = ("ministarstvo", "vlada", "skupština", "agencija", "sud", "tužilaštvo", "organ")
    return [name for name in names if any(marker in name.lower() for marker in generic_markers)]


def explicit_institution_names(row: dict[str, Any]) -> list[str]:
    text = source(row)
    matches = re.findall(r"\b(?:Ministarstvo|Vlada|Narodna skupština|Agencija|Sud|Tužilaštvo)[^,.;]{0,80}", text)
    return [compact(match) for match in matches]


def replacement_institution(current: str = "") -> str:
    options = [
        "Ministarstvo kulture",
        "Ministarstvo finansija",
        "Ministarstvo pravde",
        "Vlada Republike Srbije",
        "Narodna skupština",
        "Agencija za privredne registre",
    ]
    current_l = current.lower()
    for option in options:
        if option.lower() not in current_l:
            return option
    return "Ministarstvo kulture"


def make_mutation(
    row: dict[str, Any],
    mutation_type: str,
    label: str,
    article_text: str,
    proposal_span: str,
    existing_span: str,
    rationale: str,
    conflict_type: str | None = None,
    rule_id: str | None = None,
) -> Mutation:
    return Mutation(
        article_text=compact(article_text),
        label=label,
        mutation_type=mutation_type,
        conflict_type=conflict_type or (mutation_type if label == "conflict" else ""),
        rule_id=rule_id or RULE_IDS.get(mutation_type, ""),
        proposal_span=proposal_span,
        existing_span=existing_span,
        rationale=rationale,
        seed=seed_info(row),
    )


def mutate_deadline(row: dict[str, Any]) -> Mutation | None:
    original = source(row)
    match = EXPLICIT_DEADLINE_RE.search(original)
    if not match:
        return None
    days = int(match.group(2))
    new_days = days + 15 if days <= 30 else max(1, days - 15)
    text = EXPLICIT_DEADLINE_RE.sub(lambda item: f"{item.group(1)}{new_days}{item.group(3)}", original, count=1)
    return make_mutation(row, "deadline_conflict", "conflict", text, f"{new_days} dana", f"{days} dana", "Ista obaveza ili postupak ima razlicit rok.")


def mutate_competent_institution(row: dict[str, Any]) -> Mutation | None:
    names = explicit_institution_names(row)
    if not names:
        return None
    old = names[0]
    if len(old) < 4 or old.lower() in {"organ", "nadležni organ", "predsednik"}:
        return None
    new = replacement_institution(old)
    text, changed = regex_replace(source(row), old, new)
    if not changed:
        text = f"{new} je nadležno za {obj(row)}."
    return make_mutation(row, "changed_competent_institution", "conflict", text, new, old, "Predlog menja nadlezni organ za isti slucaj.")


def mutate_competence_transfer(row: dict[str, Any]) -> Mutation | None:
    names = institution_names(row)
    if row.get("norm_polarity") not in {"competence", "obligation", "permission"} and not names:
        return None
    old = names[0] if names else subject(row)
    if len(old) < 4:
        return None
    new = replacement_institution(old)
    text = f"{new} preuzima nadležnost za {obj(row)}, umesto organa koji je za to određen važećim propisom."
    return make_mutation(row, "competence_transfer", "conflict", text, new, old, "Nadleznost je prebacena na drugi organ.")


def mutate_permission_to_prohibition(row: dict[str, Any]) -> Mutation | None:
    if row.get("norm_polarity") != "permission":
        return None
    text = f"{subject(row)} ne sme da {obj(row)}."
    return make_mutation(row, "permission_to_prohibition", "conflict", text, "ne sme", "može", "Predlog zabranjuje ono sto vazeca norma dozvoljava.")


def mutate_obligation_to_prohibition(row: dict[str, Any]) -> Mutation | None:
    if row.get("norm_polarity") != "obligation":
        return None
    original = source(row)
    for pattern, replacement, existing_span in OBLIGATION_TO_PROHIBITION_PATTERNS:
        text, count = pattern.subn(replacement, original, count=1)
        if count:
            return make_mutation(
                row,
                "obligation_to_prohibition",
                "conflict",
                text,
                replacement,
                existing_span,
                "Predlog zabranjuje izvrsenje postojece obaveze.",
            )
    return None


def mutate_changed_subject(row: dict[str, Any]) -> Mutation | None:
    old = subject(row)
    if len(old) < 4:
        return None
    new = "strano pravno lice"
    text, changed = regex_replace(source(row), old, new)
    if not changed:
        text = f"{new} ima prava i obaveze koje su u važećem propisu određene za: {old}."
    return make_mutation(row, "changed_norm_subject", "conflict", text, new, old, "Promenjen je adresat ili pravna rola norme.")


def mutate_material_object(row: dict[str, Any]) -> Mutation | None:
    old = obj(row)
    if len(old) < 8:
        return None
    new = "organizovanje sportskog klađenja i drugih igara na sreću"
    text, changed = regex_replace(source(row), old[:140], new)
    if not changed:
        text = f"{subject(row)} obavlja {new}, iako važeći propis uređuje {old}."
    return make_mutation(row, "material_object_changed", "conflict", text, new, old[:180], "Materijalni objekat norme je promenjen.")


def mutate_exception_removed(row: dict[str, Any]) -> Mutation | None:
    exceptions = row.get("exceptions") or []
    if not exceptions:
        return None
    old = exceptions[0]
    text = f"{source(row)} Pravilo iz ovog člana primenjuje se bez izuzetka."
    return make_mutation(row, "exception_removed", "conflict", text, "bez izuzetka", old, "Predlog uklanja vazeci izuzetak.")


def mutate_condition_removed(row: dict[str, Any]) -> Mutation | None:
    conditions = row.get("conditions") or []
    if not conditions:
        return None
    old = conditions[0]
    text = f"{source(row)} Pravilo iz ovog člana primenjuje se bez uslova."
    return make_mutation(row, "condition_removed", "conflict", text, "bez uslova", old, "Predlog uklanja uslov primene norme.")


def mutate_definition_changed(row: dict[str, Any]) -> Mutation | None:
    if row.get("norm_polarity") != "definition":
        return None
    old = obj(row)
    if len(old) < 8:
        return None
    new = "pojam sa suprotnim i širim značenjem od značenja utvrđenog važećim propisom"
    text = f"{source(row)} U smislu ovog propisa, {subject(row)} označava {new}."
    return make_mutation(row, "definition_changed", "conflict", text, new, old[:180], "Promenjena je definicija istog pojma.")


def mutate_sanction_changed(row: dict[str, Any]) -> Mutation | None:
    sanction = row.get("sanction") or {}
    old = compact(sanction.get("text") or sanction.get("amount") or "")
    source_text = source(row)
    source_norm = source_text.lower()
    real_sanction_marker = re.search(
        r"kazni[cć]e se|kaznice se|kazniti|novčanom kaznom|novcana kazna|novčanom|zatvor|prekršaj.*kazn|kazna od",
        source_norm,
        re.IGNORECASE,
    )
    if not old and row.get("norm_polarity") != "sanction" and not real_sanction_marker:
        return None
    if not real_sanction_marker and "sankcij" in source_norm and row.get("norm_polarity") != "sanction":
        return None
    old = old or "postojeća sankcija"
    new = "zatvorska kazna od 30 do 60 dana"
    text = f"{source_text} Umesto propisane sankcije, za istu povredu izriče se {new}."
    return make_mutation(row, "sanction_changed", "conflict", text, new, old[:180], "Predlog menja vrstu ili meru sankcije.")


def mutate_territory_scope(row: dict[str, Any]) -> Mutation | None:
    text = source(row)
    old = "Republike Srbije" if "Republike Srbije" in text else "Republika Srbija"
    if old not in text and not row.get("filters", {}).get("territory"):
        return None
    new = "Republike Moldavije"
    changed, ok = regex_replace(text, old, new)
    if not ok:
        changed = compact(text) + " Ovo pravilo važi na teritoriji Republike Moldavije."
    return make_mutation(row, "territory_scope_conflict", "conflict", changed, new, old, "Predlog menja teritorijalni opseg iste norme.")


def mutate_time_scope(row: dict[str, Any]) -> Mutation | None:
    text = source(row)
    match = re.search(r"\b20\d{2}\.\s+godine\b", text)
    old = match.group(0) if match else ""
    new = "2002. godine"
    changed = re.sub(r"\b20\d{2}\.\s+godine\b", new, text, count=1) if old else text + " Primenjuje se od 1. januara 2002. godine."
    return make_mutation(row, "time_scope_conflict", "conflict", changed, new, old or "budući datum", "Predlog uvodi vremenski opseg koji je u suprotnosti sa vazecim rezimom.")


def mutate_hierarchy(row: dict[str, Any]) -> Mutation | None:
    if row.get("hierarchy_level") not in {"law", "bylaw", "rulebook", "decision"}:
        return None
    text = f"Sadržaj prava i obaveza iz ovog člana utvrđuje Ustav, bez obzira na važeći propis koji uređuje {obj(row)}."
    return make_mutation(row, "hierarchy_conflict", "conflict", text, "Ustav", row.get("hierarchy_level") or "važeći propis", "Predlog pogresno prebacuje normativni osnov na drugi hijerarhijski nivo.")


def mutate_wrong_reference(row: dict[str, Any]) -> Mutation | None:
    text = source(row)
    if "zakon" in text.lower():
        changed = re.sub("zakon", "Krivični zakonik", text, count=1, flags=re.IGNORECASE)
        return make_mutation(row, "wrong_reference", "conflict", changed, "Krivični zakonik", "zakon", "Predlog upucuje na pogresan propis.")
    changed = text + " Ovo pravo uređuje Krivični zakonik."
    return make_mutation(row, "wrong_reference", "conflict", changed, "Krivični zakonik", "važeći propis", "Predlog upucuje na pogresan propis.")


def negative_different_territory(row: dict[str, Any]) -> Mutation | None:
    text = source(row) + " Ovo pravilo važi samo za postupke na teritoriji autonomne pokrajine."
    return make_mutation(row, "different_territory", "no_conflict", text, "teritoriji autonomne pokrajine", "", "Razlika je u teritorijalnom opsegu, pa nije direktan konflikt.", "no_conflict", "")


def negative_different_procedure(row: dict[str, Any]) -> Mutation | None:
    text = source(row) + " Ovo pravilo se primenjuje isključivo u posebnom postupku javne evidencije."
    return make_mutation(row, "different_procedure", "no_conflict", text, "posebnom postupku javne evidencije", "", "Razlika je u postupku, pa nije direktan konflikt.", "no_conflict", "")


def negative_different_institution(row: dict[str, Any]) -> Mutation | None:
    text = f"Sintetički nezavisni organ uređuje posebno pitanje koje nije u nadležnosti organa iz važeće norme: {obj(row)}."
    return make_mutation(row, "different_institution", "no_conflict", text, "Sintetički nezavisni organ", "", "Razlika je u instituciji i domenu primene.", "no_conflict", "")


def negative_exception_added(row: dict[str, Any]) -> Mutation | None:
    text = source(row) + " Izuzetno, pravilo se ne primenjuje ako je posebnim zakonom drukčije uređeno."
    return make_mutation(row, "exception_added", "no_conflict", text, "Izuzetno", "", "Predlog dodaje poseban izuzetak, ne negira osnovnu normu.", "no_conflict", "")


def negative_condition_narrowed(row: dict[str, Any]) -> Mutation | None:
    text = "Ako se radi o užoj kategoriji slučajeva, " + source(row)
    return make_mutation(row, "condition_narrowed", "no_conflict", text, "užoj kategoriji slučajeva", "", "Predlog uređuje uži uslovljeni slučaj.", "no_conflict", "")


def negative_same_rule_explanation(row: dict[str, Any]) -> Mutation | None:
    text = source(row) + " Ova odredba se dodatno obrazlaže radi jednoobrazne primene."
    return make_mutation(row, "same_rule_with_explanation", "no_conflict", text, "dodatno obrazlaže", "", "Predlog dodaje obrazlozenje bez kontradikcije.", "no_conflict", "")


def negative_different_domain(row: dict[str, Any]) -> Mutation | None:
    text = f"U oblasti sporta i omladine, {subject(row)} može urediti pitanje koje se samo jezički dodiruje sa: {obj(row)}."
    return make_mutation(row, "different_legal_domain", "no_conflict", text, "oblasti sporta i omladine", "", "Sličan tekst je iz drugog pravnog domena.", "no_conflict", "")


POSITIVE_MUTATORS: dict[str, Callable[[dict[str, Any]], Mutation | None]] = {
    "changed_competent_institution": mutate_competent_institution,
    "competence_transfer": mutate_competence_transfer,
    "deadline_conflict": mutate_deadline,
    "permission_to_prohibition": mutate_permission_to_prohibition,
    "obligation_to_prohibition": mutate_obligation_to_prohibition,
    "changed_norm_subject": mutate_changed_subject,
    "material_object_changed": mutate_material_object,
    "exception_removed": mutate_exception_removed,
    "condition_removed": mutate_condition_removed,
    "definition_changed": mutate_definition_changed,
    "sanction_changed": mutate_sanction_changed,
    "territory_scope_conflict": mutate_territory_scope,
    "time_scope_conflict": mutate_time_scope,
    "hierarchy_conflict": mutate_hierarchy,
    "wrong_reference": mutate_wrong_reference,
}

NEGATIVE_MUTATORS: dict[str, Callable[[dict[str, Any]], Mutation | None]] = {
    "different_territory": negative_different_territory,
    "different_procedure": negative_different_procedure,
    "different_institution": negative_different_institution,
    "exception_added": negative_exception_added,
    "condition_narrowed": negative_condition_narrowed,
    "same_rule_with_explanation": negative_same_rule_explanation,
    "different_legal_domain": negative_different_domain,
}


def planned_mutations(plan: dict[str, int], total: int) -> list[str]:
    items = [name for name, count in plan.items() for _ in range(count)]
    if len(items) >= total:
        return items[:total]
    cycle = list(plan)
    index = 0
    while len(items) < total:
        items.append(cycle[index % len(cycle)])
        index += 1
    return items


def pick_mutation(rows: list[dict[str, Any]], mutator: Callable[[dict[str, Any]], Mutation | None], rng: random.Random) -> Mutation:
    for row in rng.sample(rows, len(rows)):
        mutation = mutator(row)
        if mutation and len(mutation.article_text) >= 40:
            return mutation
    raise RuntimeError(f"Could not generate mutation for {mutator.__name__}")


def proposal_header(case_id: str, profile: str) -> str:
    return f"PREDLOG ZAKONA\no sintetičkom testu konflikata {case_id}\n\n"


def render_proposal(case_id: str, profile: str, mutations: list[Mutation]) -> str:
    parts = [proposal_header(case_id, profile)]
    for index, mutation in enumerate(mutations, 1):
        parts.append(f"Član {index}.\n{mutation.article_text}\n")
    return "\n".join(parts).rstrip() + "\n"


def label_from_mutation(case_id: str, filename: str, article: int, mutation: Mutation, index: int) -> dict[str, Any]:
    return {
        "mutation_id": f"{case_id}_M{index:02d}",
        "proposal_file": filename,
        "proposal_article": str(article),
        "expected_verdict": mutation.label,
        "conflict_type": mutation.conflict_type,
        "rule_id": mutation.rule_id,
        "mutation_type": mutation.mutation_type,
        "proposal_span": mutation.proposal_span,
        "existing_span": mutation.existing_span,
        "rationale": mutation.rationale,
        "existing_assertion_uid": mutation.seed["assertion_uid"],
        "existing_assertion_id": mutation.seed["assertion_id"],
        "existing_doc_id": mutation.seed["doc_id"],
        "existing_article": mutation.seed["article_num"],
        "existing_source_path": mutation.seed["source_path"],
        "seed_source_text": mutation.seed["source_text"],
    }


def make_file(
    output_dir: Path,
    case_number: int,
    profile: str,
    mutations: list[Mutation],
) -> dict[str, Any]:
    case_id = f"SYNPROP_{case_number:04d}"
    suffix = mutations[0].mutation_type if len(mutations) == 1 else "mixed"
    filename = f"{case_id}_{suffix}.txt"
    proposal_path = output_dir / "proposals" / filename
    proposal_path.parent.mkdir(parents=True, exist_ok=True)
    proposal_path.write_text(render_proposal(case_id, profile, mutations), encoding="utf-8")
    labels = [label_from_mutation(case_id, filename, idx, mutation, idx) for idx, mutation in enumerate(mutations, 1)]
    return {
        "case_id": case_id,
        "filename": filename,
        "profile": profile,
        "article_count": len(mutations),
        "expected_conflicts": [item for item in labels if item["expected_verdict"] == "conflict"],
        "expected_non_conflicts": [item for item in labels if item["expected_verdict"] == "no_conflict"],
        "mutations": labels,
    }


def write_manifest(output_dir: Path, docs: list[dict[str, Any]], seed_profile: dict[str, Any], args: argparse.Namespace) -> None:
    mutation_counts = Counter()
    verdict_counts = Counter()
    for doc in docs:
        for mutation in doc["mutations"]:
            mutation_counts[mutation["mutation_type"]] += 1
            verdict_counts[mutation["expected_verdict"]] += 1
    manifest = {
        "schema_version": 1,
        "generator": "generate_mutated_proposals.py",
        "db": str(args.db),
        "seed": args.seed,
        "output_dir": str(output_dir),
        "seed_profile": seed_profile,
        "file_count": len(docs),
        "mutation_counts": dict(mutation_counts),
        "verdict_counts": dict(verdict_counts),
        "documents": docs,
    }
    write_json(output_dir / "gold_labels.json", manifest)
    write_json(output_dir / "mutation_manifest.json", {k: v for k, v in manifest.items() if k != "documents"})
    lines = [
        "# Synthetic Mutated Proposals",
        "",
        f"- files: `{len(docs)}`",
        f"- seed: `{args.seed}`",
        f"- db: `{args.db}`",
        f"- seed_dir: `{args.seed_dir}`",
        "",
        "## Verdict Counts",
        "",
        "| Verdict | Count |",
        "|---|---:|",
    ]
    for key, value in sorted(verdict_counts.items()):
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Mutation Counts", "", "| Mutation | Count |", "|---|---:|"])
    for key, value in sorted(mutation_counts.items()):
        lines.append(f"| {key} | {value} |")
    (output_dir / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate(args: argparse.Namespace) -> None:
    if args.output_dir.exists():
        if not args.overwrite:
            raise SystemExit(f"Output dir exists: {args.output_dir}. Pass --overwrite.")
        shutil.rmtree(args.output_dir)
    rng = random.Random(args.seed)
    rows = load_source_rows(args.db, args.max_source_rows)
    rng.shuffle(rows)
    if not rows:
        raise SystemExit("No source assertions loaded.")
    seed_profile = read_seed_profile(args.seed_dir)
    docs: list[dict[str, Any]] = []
    case_number = 1

    for mutation_name in planned_mutations(POSITIVE_PLAN, args.positive_files):
        mutation = pick_mutation(rows, POSITIVE_MUTATORS[mutation_name], rng)
        docs.append(make_file(args.output_dir, case_number, "positive_single", [mutation]))
        case_number += 1

    for mutation_name in planned_mutations(NEGATIVE_PLAN, args.negative_files):
        mutation = pick_mutation(rows, NEGATIVE_MUTATORS[mutation_name], rng)
        docs.append(make_file(args.output_dir, case_number, "negative_single", [mutation]))
        case_number += 1

    positive_cycle = planned_mutations(POSITIVE_PLAN, args.mixed_files * 2)
    negative_cycle = planned_mutations(NEGATIVE_PLAN, args.mixed_files)
    for index in range(args.mixed_files):
        mutations = [
            pick_mutation(rows, POSITIVE_MUTATORS[positive_cycle[index * 2]], rng),
            pick_mutation(rows, POSITIVE_MUTATORS[positive_cycle[index * 2 + 1]], rng),
            pick_mutation(rows, NEGATIVE_MUTATORS[negative_cycle[index]], rng),
        ]
        docs.append(make_file(args.output_dir, case_number, "mixed", mutations))
        case_number += 1

    write_manifest(args.output_dir, docs, seed_profile, args)
    print(f"Done. files={len(docs)} output={args.output_dir}")


def main() -> int:
    args = parse_args()
    generate(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
