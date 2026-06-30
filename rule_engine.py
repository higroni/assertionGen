#!/usr/bin/env python3
"""First-pass high-precision rule engine for legal assertion conflicts."""

from __future__ import annotations

import argparse
import difflib
import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

import validate_assertions as validator
from applicability_filter import applicability_verdict


DEFAULT_AS_OF_DATE = "2026-06-28"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run rule engine over two assertion JSON files.")
    parser.add_argument("--proposal-file", type=Path, required=True)
    parser.add_argument("--existing-file", type=Path, required=True)
    parser.add_argument("--as-of-date", default=DEFAULT_AS_OF_DATE)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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


def token_set(value: Any) -> set[str]:
    if isinstance(value, list):
        text = " ".join(str(x) for x in value)
    else:
        text = str(value or "")
    normalized = validator.normalize_token(text).replace("_", " ")
    return {token for token in normalized.split() if len(token) >= 3}


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def polarity(assertion: dict[str, Any]) -> str:
    return compact(assertion.get("norm_polarity")).lower()


def action_type(assertion: dict[str, Any]) -> str:
    return compact(first_dict(assertion.get("action")).get("action_type")).lower()


def subject_text(assertion: dict[str, Any]) -> str:
    subject = first_dict(assertion.get("subject"))
    return compact(subject.get("normalized") or subject.get("text"))


def object_text(assertion: dict[str, Any]) -> str:
    obj = first_dict(assertion.get("object"))
    return compact(obj.get("normalized") or obj.get("text"))


def doc_id(assertion: dict[str, Any]) -> str:
    return compact(assertion.get("doc_id"))


def source_text(assertion: dict[str, Any]) -> str:
    return compact(assertion.get("source_text"))


def normalized_source_text(assertion: dict[str, Any]) -> str:
    return validator.normalize_token(source_text(assertion)).replace("_", " ")


def same_source_text(proposal: dict[str, Any], existing: dict[str, Any]) -> bool:
    left = normalized_source_text(proposal)
    right = normalized_source_text(existing)
    return bool(left and right and left == right)


def raw_source_fallback(assertion: dict[str, Any]) -> bool:
    return bool(assertion.get("raw_source_fallback"))


def conditions(assertion: dict[str, Any]) -> list[str]:
    return list_values(assertion.get("conditions"))


def exceptions(assertion: dict[str, Any]) -> list[str]:
    return list_values(assertion.get("exceptions"))


def institution_ids(assertion: dict[str, Any]) -> set[str]:
    scope = first_dict(assertion.get("scope"))
    ids = set(list_values(scope.get("institution_ids")))
    if ids:
        return ids
    return token_set(scope.get("institutions"))


def is_valid_on(assertion: dict[str, Any], as_of_date: str) -> bool:
    if not as_of_date:
        return True
    try:
        probe = date.fromisoformat(as_of_date)
    except ValueError:
        return True
    validity = first_dict(assertion.get("validity"))
    metadata = first_dict(assertion.get("document_metadata"))
    valid_to = validity.get("valid_to") if validity.get("valid_to") is not None else metadata.get("valid_to")
    if isinstance(valid_to, str) and valid_to:
        try:
            return date.fromisoformat(valid_to) > probe
        except ValueError:
            return True
    status = compact(metadata.get("status")).lower()
    return status not in {"inactive", "expired", "repealed"}


NUMERAL_VALUES = {
    "jedan": 1,
    "jedna": 1,
    "jedno": 1,
    "jednom": 1,
    "dva": 2,
    "dve": 2,
    "dvije": 2,
    "tri": 3,
    "cetiri": 4,
    "pet": 5,
    "sest": 6,
    "sedam": 7,
    "osam": 8,
    "devet": 9,
    "deset": 10,
    "jedanaest": 11,
    "dvanaest": 12,
    "trinaest": 13,
    "cetrnaest": 14,
    "petnaest": 15,
    "sesnaest": 16,
    "sedamnaest": 17,
    "osamnaest": 18,
    "devetnaest": 19,
    "dvadeset": 20,
    "trideset": 30,
}

TIME_UNIT_TO_DAYS = {
    "dan": 1,
    "dana": 1,
    "mesec": 30,
    "meseca": 30,
    "meseci": 30,
    "mjesec": 30,
    "mjeseca": 30,
    "mjeseci": 30,
    "godina": 365,
    "godine": 365,
    "godinu": 365,
    "godisnje": 365,
}


def parse_number_phrase(value: str) -> int | None:
    tokens = [token for token in value.split() if token]
    if not tokens:
        return None
    if len(tokens) == 1:
        return NUMERAL_VALUES.get(tokens[0])
    if len(tokens) == 2 and tokens[0] in {"dvadeset", "trideset"}:
        second = NUMERAL_VALUES.get(tokens[1])
        if second and second < 10:
            return NUMERAL_VALUES[tokens[0]] + second
    return None


def duration_days_from_text(value: str) -> int | None:
    if not value:
        return None
    normalized = validator.normalize_token(value).replace("_", " ")
    unit_pattern = "|".join(sorted(TIME_UNIT_TO_DAYS, key=len, reverse=True))
    number_match = re.search(rf"\b(\d{{1,4}})\.?\s+({unit_pattern})\b", normalized)
    if number_match:
        number = int(number_match.group(1))
        unit = number_match.group(2)
        if TIME_UNIT_TO_DAYS[unit] == 365 and number > 100:
            return None
        if TIME_UNIT_TO_DAYS[unit] == 30 and number > 120:
            return None
        return number * TIME_UNIT_TO_DAYS[unit]
    if "jednom godisnje" in normalized:
        return 365
    words = "|".join(sorted(NUMERAL_VALUES, key=len, reverse=True))
    word_match = re.search(rf"\b((?:{words})(?:\s+(?:{words}))?)\s+({unit_pattern})\b", normalized)
    if word_match:
        number = parse_number_phrase(word_match.group(1))
        if number:
            return number * TIME_UNIT_TO_DAYS[word_match.group(2)]
    return None


def deadline_days(assertion: dict[str, Any]) -> int | None:
    temporal = first_dict(assertion.get("temporal"))
    value = temporal.get("deadline_days")
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    for text in (compact(temporal.get("deadline_text")), source_text(assertion)):
        match = re.search(r"\b(\d{1,4})\s+dana\b", text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        days = duration_days_from_text(text)
        if days:
            return days
    return None


def duration_is_age_limit(assertion: dict[str, Any]) -> bool:
    text = validator.normalize_token(source_text(assertion)).replace("_", " ")
    return bool(re.search(r"\b(?:do|od|najvise\s+do)?\s*\d{1,3}\s+godin[aeu]\s+starosti\b", text))


def is_commencement_or_application_clause(assertion: dict[str, Any]) -> bool:
    text = validator.normalize_token(source_text(assertion)).replace("_", " ")
    return any(
        marker in text
        for marker in (
            "stupa na snagu",
            "primenjuje se od",
            "pocinje da se primenjuje",
            "poceti da se primenjuje",
        )
    )


def is_broad_scope_clause(assertion: dict[str, Any]) -> bool:
    text = validator.normalize_token(source_text(assertion)).replace("_", " ").strip()
    if "u daljem tekstu" in text:
        return False
    return bool(
        re.match(
            r"^ovim\s+(?:zakonom|pravilnikom|uredbom|odlukom)\s+"
            r"(?:se\s+)?(?:uredjuje|uredjuju|utvrdjuje|utvrdjuju|propisuje|propisuju)",
            text,
        )
    )


def sanction_text(assertion: dict[str, Any]) -> str:
    sanction = first_dict(assertion.get("sanction"))
    return compact(" ".join([str(sanction.get("type") or ""), str(sanction.get("canonical_type") or ""), str(sanction.get("amount") or ""), str(sanction.get("text") or "")]))


def source_or_object_similarity(proposal: dict[str, Any], existing: dict[str, Any]) -> float:
    source_sim = jaccard(token_set(source_text(proposal)), token_set(source_text(existing)))
    object_sim = jaccard(token_set(object_text(proposal)), token_set(object_text(existing)))
    return max(source_sim, object_sim)


def source_char_similarity(proposal: dict[str, Any], existing: dict[str, Any]) -> float:
    p_text = normalized_source_text(proposal)
    e_text = normalized_source_text(existing)
    if not p_text or not e_text:
        return 0.0
    return difflib.SequenceMatcher(None, p_text, e_text, autojunk=False).ratio()


def enough_same_topic(proposal: dict[str, Any], existing: dict[str, Any], threshold: float = 0.12) -> bool:
    left = token_set(" ".join([subject_text(proposal), object_text(proposal), source_text(proposal)]))
    right = token_set(" ".join([subject_text(existing), object_text(existing), source_text(existing)]))
    return jaccard(left, right) >= threshold


def real_proposal_pair(proposal: dict[str, Any]) -> bool:
    return doc_id(proposal).upper().startswith("PROPOSAL_")


def relaxed_applicability(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    """Allow rule checks for real proposal pairs where text is clearly aligned but metadata is sparse."""
    if app.get("same_case") or not real_proposal_pair(proposal):
        return None
    if (
        source_or_object_similarity(proposal, existing) < 0.45
        and source_char_similarity(proposal, existing) < 0.50
        and not enough_same_topic(proposal, existing, 0.28)
    ):
        return None
    relaxed = deepcopy(app)
    relaxed["same_case"] = True
    relaxed["score"] = max(float(relaxed.get("score") or 0.0), 0.7)
    relaxed["relaxed_from_same_case"] = False
    relaxed["relaxed_reason"] = "real_proposal_textual_alignment"
    relaxed["relaxed_blocking_differences"] = relaxed.get("blocking_differences", [])
    relaxed["blocking_differences"] = []
    relaxed["matched_dimensions"] = sorted(set(relaxed.get("matched_dimensions", [])) | {"text_similarity_relaxed"})
    relaxed["uncertain_dimensions"] = sorted(set(relaxed.get("uncertain_dimensions", [])) | {"metadata_incomplete_relaxed"})
    return relaxed


def slot_diff(slot: str, proposal_value: Any, existing_value: Any, reason: str = "") -> dict[str, Any]:
    return {
        "slot": slot,
        "proposal": proposal_value,
        "existing": existing_value,
        "reason": reason,
    }


def verdict(
    rule_id: str,
    preliminary_verdict: str,
    confidence: float,
    conflict_type: str = "",
    slot_diffs: list[dict[str, Any]] | None = None,
    applicability: dict[str, Any] | None = None,
    reason: str = "",
) -> dict[str, Any]:
    return {
        "rule_id": rule_id,
        "preliminary_verdict": preliminary_verdict,
        "confidence": round(confidence, 4),
        "conflict_type": conflict_type,
        "slot_diffs": slot_diffs or [],
        "applicability": applicability or {},
        "reason": reason,
    }


def analyze_pair(proposal: dict[str, Any], existing: dict[str, Any], as_of_date: str = DEFAULT_AS_OF_DATE) -> dict[str, Any]:
    app = applicability_verdict(proposal, existing, as_of_date)
    if not is_valid_on(existing, as_of_date):
        return verdict(
            "VALIDITY_BLOCK_001",
            "no_conflict",
            0.98,
            applicability=app,
            reason="Existing assertion is not valid on as_of_date.",
        )
    if same_source_text(proposal, existing):
        return verdict(
            "IDENTICAL_SOURCE_TEXT_001",
            "no_conflict",
            0.99,
            applicability=app,
            reason="Proposal and existing assertion have identical normalized source text.",
        )
    if not app.get("same_case"):
        relaxed = relaxed_applicability(proposal, existing, app)
        if relaxed:
            for rule in (
                rule_permission_prohibition,
                rule_obligation_prohibition,
                rule_changed_norm_subject,
                rule_deadline_conflict,
                rule_sanction_changed,
                rule_competence_transfer,
                rule_definition_changed,
                rule_material_text_changed,
            ):
                result = rule(proposal, existing, relaxed)
                if result:
                    return result
        return verdict(
            "APPLICABILITY_BLOCK_001",
            "no_conflict",
            0.95,
            applicability=app,
            reason="Applicability filter found blocking differences.",
        )

    negative = special_no_conflict_rules(proposal, existing, app)
    if negative:
        return negative

    for rule in (
        rule_permission_prohibition,
        rule_obligation_prohibition,
        rule_deadline_conflict,
        rule_competence_transfer,
        rule_changed_norm_subject,
        rule_exception_removed,
        rule_condition_removed,
        rule_definition_changed,
        rule_sanction_changed,
        rule_material_text_changed,
    ):
        result = rule(proposal, existing, app)
        if result:
            return result

    return verdict(
        "NO_RULE_MATCH_001",
        "uncertain",
        0.35,
        applicability=app,
        reason="No high-precision rule matched.",
    )


def special_no_conflict_rules(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    numeric_delta = numeric_signature(source_text(proposal)) != numeric_signature(source_text(existing))
    high_text_alignment = source_char_similarity(proposal, existing) >= 0.75 or source_or_object_similarity(proposal, existing) >= 0.55
    prop_ex = exceptions(proposal)
    exist_ex = exceptions(existing)
    if prop_ex and not exist_ex:
        if numeric_delta and high_text_alignment:
            return None
        return verdict(
            "SPECIAL_EXCEPTION_NO_CONFLICT_001",
            "no_conflict",
            0.86,
            applicability=app,
            slot_diffs=[slot_diff("exceptions", prop_ex, exist_ex, "Proposal adds an exception/special case.")],
            reason="Proposal appears to add an exception rather than contradict the general rule.",
        )
    prop_cond = conditions(proposal)
    exist_cond = conditions(existing)
    if prop_cond and not exist_cond:
        if numeric_delta and high_text_alignment:
            return None
        existing_source = normalized_source_text(existing)
        condition_already_in_existing_text = any(
            validator.normalize_token(cond).replace("_", " ") in existing_source
            for cond in prop_cond
            if cond
        )
        if condition_already_in_existing_text:
            return None
        return verdict(
            "NARROWER_CONDITION_NO_CONFLICT_001",
            "no_conflict",
            0.84,
            applicability=app,
            slot_diffs=[slot_diff("conditions", prop_cond, exist_cond, "Proposal narrows the case by adding a condition.")],
            reason="Proposal appears to regulate a narrower conditioned case.",
        )
    return None


def rule_permission_prohibition(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    p, e = polarity(proposal), polarity(existing)
    if {p, e} != {"permission", "prohibition"}:
        return None
    if not enough_same_topic(proposal, existing, 0.08):
        return None
    conflict_type = "permission_to_prohibition" if p == "prohibition" else "prohibition_to_permission"
    return verdict(
        "POLARITY_PERMISSION_PROHIBITION_001",
        "possible_conflict",
        0.94,
        conflict_type,
        [slot_diff("norm_polarity", p, e, "Permission and prohibition cannot both govern the same case.")],
        app,
        "Permission/prohibition contradiction.",
    )


def rule_obligation_prohibition(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    p, e = polarity(proposal), polarity(existing)
    if {p, e} != {"obligation", "prohibition"}:
        return None
    if not enough_same_topic(proposal, existing, 0.08):
        return None
    conflict_type = "obligation_to_prohibition" if p == "prohibition" and e == "obligation" else "contradictory_obligation"
    return verdict(
        "POLARITY_OBLIGATION_PROHIBITION_001",
        "possible_conflict",
        0.93,
        conflict_type,
        [slot_diff("norm_polarity", p, e, "Obligation and prohibition collide for the same case.")],
        app,
        "Obligation/prohibition contradiction.",
    )


def rule_deadline_conflict(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    p_days = deadline_days(proposal)
    e_days = deadline_days(existing)
    if not p_days or not e_days or p_days == e_days:
        return None
    if duration_is_age_limit(proposal) or duration_is_age_limit(existing):
        return None
    if not enough_same_topic(proposal, existing, 0.08):
        return None
    return verdict(
        "DEADLINE_CONFLICT_001",
        "possible_conflict",
        0.92,
        "deadline_conflict",
        [slot_diff("deadline_days", p_days, e_days, "Different deadlines for the same obligation/procedure.")],
        app,
        "Deadline differs for the same case.",
    )


def rule_competence_transfer(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    competence_related = "competence" in {polarity(proposal), polarity(existing), action_type(proposal), action_type(existing)}
    if not competence_related:
        return None
    competence_text = validator.normalize_token(" ".join([source_text(proposal), source_text(existing)])).replace("_", " ")
    if not any(marker in competence_text for marker in ("nadlez", "ovlasc", "ovlas", "kompetenc")):
        return None
    p_ids = institution_ids(proposal)
    e_ids = institution_ids(existing)
    if not p_ids or not e_ids or p_ids & e_ids:
        return None
    return verdict(
        "COMPETENCE_TRANSFER_001",
        "possible_conflict",
        0.9,
        "competence_transfer",
        [slot_diff("institution_ids", sorted(p_ids), sorted(e_ids), "Competence assigned to different institutions.")],
        app,
        "Competence appears to be transferred to a different institution.",
    )


def rule_changed_norm_subject(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    if raw_source_fallback(proposal):
        return None
    if polarity(proposal) != polarity(existing):
        return None
    if polarity(proposal) not in {"obligation", "competence", "permission", "prohibition"}:
        return None
    p_subject = subject_text(proposal)
    e_subject = subject_text(existing)
    if not p_subject or not e_subject:
        return None
    subject_sim = jaccard(token_set(p_subject), token_set(e_subject))
    if subject_sim >= 0.45:
        return None
    if source_or_object_similarity(proposal, existing) < 0.55:
        return None
    conflict_type = "changed_competent_institution" if polarity(proposal) == "competence" else "changed_norm_subject"
    return verdict(
        "NORM_SUBJECT_CHANGED_001",
        "possible_conflict",
        0.88,
        conflict_type,
        [slot_diff("subject", p_subject, e_subject, "Same/similar norm text assigns the rule to a different subject/addressat.")],
        app,
        "Subject/addressat differs for the same or highly similar norm.",
    )


def rule_exception_removed(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    prop_ex = exceptions(proposal)
    exist_ex = exceptions(existing)
    if prop_ex or not exist_ex:
        return None
    return verdict(
        "EXCEPTION_REMOVED_001",
        "possible_conflict",
        0.88,
        "exception_removed",
        [slot_diff("exceptions", prop_ex, exist_ex, "Proposal removes an existing exception.")],
        app,
        "Existing exception appears removed.",
    )


def rule_condition_removed(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    prop_cond = conditions(proposal)
    exist_cond = conditions(existing)
    if prop_cond or not exist_cond:
        return None
    if source_or_object_similarity(proposal, existing) < 0.55:
        return None
    return verdict(
        "CONDITION_REMOVED_001",
        "possible_conflict",
        0.87,
        "condition_removed",
        [slot_diff("conditions", prop_cond, exist_cond, "Proposal removes an existing condition.")],
        app,
        "Existing condition appears removed.",
    )


def rule_definition_changed(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    if "definition" not in {polarity(proposal), polarity(existing), action_type(proposal), action_type(existing)}:
        return None
    if is_commencement_or_application_clause(proposal) or is_commencement_or_application_clause(existing):
        return None
    if is_broad_scope_clause(proposal) or is_broad_scope_clause(existing):
        return None
    subj_sim = jaccard(token_set(subject_text(proposal)), token_set(subject_text(existing)))
    if subj_sim < 0.35:
        return None
    if source_or_object_similarity(proposal, existing) < 0.65:
        return None
    p_obj, e_obj = object_text(proposal), object_text(existing)
    if not p_obj or not e_obj or validator.normalize_token(p_obj) == validator.normalize_token(e_obj):
        return None
    return verdict(
        "DEFINITION_CHANGED_001",
        "possible_conflict",
        0.86,
        "definition_changed",
        [slot_diff("object.normalized", p_obj, e_obj, "Different definition content for the same/similar term.")],
        app,
        "Definition content differs.",
    )


def rule_sanction_changed(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    p_sanction = sanction_text(proposal)
    e_sanction = sanction_text(existing)
    if not p_sanction or not e_sanction:
        return None
    p_components = sanction_components(proposal)
    e_components = sanction_components(existing)
    if p_components == e_components:
        return None
    shared_types = set(p_components) & set(e_components)
    if shared_types and all(p_components[k] == e_components[k] for k in shared_types):
        return None
    if not enough_same_topic(proposal, existing, 0.05):
        return None
    subject_sim = jaccard(token_set(subject_text(proposal)), token_set(subject_text(existing)))
    if (
        subject_sim < 0.25
        and source_or_object_similarity(proposal, existing) < 0.75
        and source_char_similarity(proposal, existing) < 0.72
    ):
        return None
    return verdict(
        "SANCTION_CHANGED_001",
        "possible_conflict",
        0.86,
        "sanction_changed",
        [slot_diff("sanction", p_sanction, e_sanction, "Different sanction for same/similar violation.")],
        app,
        "Sanction differs.",
    )


def sanction_components(assertion: dict[str, Any]) -> dict[str, tuple[int, ...]]:
    text = validator.normalize_token(sanction_text(assertion)).replace("_", " ")
    components: dict[str, tuple[int, ...]] = {}
    if any(marker in text for marker in ("novcana kazna", "novcanom kaznom", "fine")):
        components["fine"] = extract_money_amounts(text)
    if any(marker in text for marker in ("zatvor", "zatvorska", "prison")):
        components["prison"] = extract_duration_numbers(text)
    if any(marker in text for marker in ("zastitna mera", "zabrane vrsenja", "protective")):
        components["protective_measure"] = extract_duration_numbers(text)
    return components


def extract_money_amounts(text: str) -> tuple[int, ...]:
    amounts: list[int] = []
    for match in re.finditer(r"\b(\d[\d\s.]*)\s*(?:novih\s+)?dinara\b", text):
        raw = re.sub(r"\D", "", match.group(1))
        if raw:
            amounts.append(int(raw))
    return tuple(amounts)


def extract_duration_numbers(text: str) -> tuple[int, ...]:
    values: list[int] = []
    unit_pattern = "|".join(sorted(TIME_UNIT_TO_DAYS, key=len, reverse=True))
    for match in re.finditer(rf"\b(\d{{1,4}})\.?\s+({unit_pattern})\b", text):
        number = int(match.group(1))
        unit = match.group(2)
        if TIME_UNIT_TO_DAYS[unit] == 365 and number > 100:
            continue
        if TIME_UNIT_TO_DAYS[unit] == 30 and number > 120:
            continue
        values.append(number * TIME_UNIT_TO_DAYS[unit])
    words = "|".join(sorted(NUMERAL_VALUES, key=len, reverse=True))
    for match in re.finditer(rf"\b((?:{words})(?:\s+(?:{words}))?)\s+({unit_pattern})\b", text):
        number = parse_number_phrase(match.group(1))
        if number:
            values.append(number * TIME_UNIT_TO_DAYS[match.group(2)])
    return tuple(values)


def rule_material_text_changed(proposal: dict[str, Any], existing: dict[str, Any], app: dict[str, Any]) -> dict[str, Any] | None:
    if not real_proposal_pair(proposal):
        return None
    if polarity(proposal) != polarity(existing) and not raw_source_fallback(proposal):
        return None
    if polarity(proposal) not in {"definition", "obligation", "permission", "prohibition", "competence"}:
        return None
    p_text = normalized_source_text(proposal)
    e_text = normalized_source_text(existing)
    if not p_text or not e_text or p_text == e_text:
        return None
    similarity = source_or_object_similarity(proposal, existing)
    min_similarity = 0.2 if raw_source_fallback(proposal) else 0.5
    if similarity < min_similarity:
        return None
    p_nums = numeric_signature(source_text(proposal))
    e_nums = numeric_signature(source_text(existing))
    subject_sim = jaccard(token_set(subject_text(proposal)), token_set(subject_text(existing)))
    object_sim = jaccard(token_set(object_text(proposal)), token_set(object_text(existing)))
    has_material_numeric_delta = p_nums != e_nums and bool(p_nums or e_nums)
    stable_threshold = 0.2 if raw_source_fallback(proposal) else 0.65
    has_stable_slot = max(subject_sim, object_sim, similarity) >= stable_threshold
    if not has_material_numeric_delta and not has_stable_slot:
        return None
    return verdict(
        "MATERIAL_TEXT_CHANGED_001",
        "possible_conflict",
        0.82,
        "material_norm_text_changed",
        [
            slot_diff("source_text", source_text(proposal), source_text(existing), "Norm text differs for a highly similar assertion."),
            slot_diff("numeric_signature", p_nums, e_nums, "Numeric values differ.") if has_material_numeric_delta else slot_diff("text_similarity", similarity, similarity, "Text differs despite high similarity."),
        ],
        app,
        "Material norm text differs for a highly similar proposal/existing assertion.",
    )


def numeric_signature(value: str) -> tuple[int, ...]:
    numbers: list[int] = []
    for match in re.finditer(r"\b\d[\d\s.]*\b", value):
        raw = re.sub(r"\D", "", match.group(0))
        if raw:
            numbers.append(int(raw))
    normalized = validator.normalize_token(value).replace("_", " ")
    for word, number in NUMERAL_VALUES.items():
        if re.search(rf"\b{re.escape(word)}\b", normalized):
            numbers.append(number)
    return tuple(numbers)


def sanction_signature(assertion: dict[str, Any]) -> tuple[str, tuple[int, ...]]:
    components = sanction_components(assertion)
    sanction_type = "+".join(sorted(components))
    numbers: list[int] = []
    for key in sorted(components):
        numbers.extend(components[key])
    return sanction_type, tuple(numbers)


def main() -> int:
    args = parse_args()
    proposal = read_json(args.proposal_file)
    existing = read_json(args.existing_file)
    print(json.dumps(analyze_pair(proposal, existing, args.as_of_date), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
