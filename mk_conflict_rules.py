"""Conservative rules for comparing marked fields in Macedonian provisions."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import re
import unicodedata


TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


def normalized_text(text: str) -> str:
    return " ".join(TOKEN.findall(unicodedata.normalize("NFC", text).casefold()))


def provision_quotes(text: str) -> Iterator[str]:
    for block in re.split(r"\n\s*\n|\n(?=[ \t]*(?:\(\d+\)|\d+\)|#{1,6}\s))", text):
        block = re.sub(r"(?m)^#{1,6}[ \t]+[^\n]*", "", block).strip()
        for sentence in re.split(r"(?<!\bчл)(?<!\bбр)(?<!\bст)\.\s+(?=[А-ЯЃЌЅЈЉЊЏ])", block):
            quote = re.sub(r"^\s*(?:\(\d+\)|\d+\))\s*", "", sentence).strip()
            if quote:
                yield quote


@dataclass(frozen=True)
class Field:
    name: str
    slot: str
    kind: str
    pattern: re.Pattern[str]
    can_be_absent: bool = False
    minimum_words: int = 7


@dataclass(frozen=True)
class NormFact:
    article: str
    quote: str
    field: str
    slot: str
    kind: str
    value: str
    context: str


FIELDS = (
    Field(
        "modality", "norm_polarity", "direct_contradiction",
        re.compile(r"\b(?P<value>не\s+е\s+дозволено|не\s+смее\s+да|не\s+може\s+да|"
                   r"забрането\s+е|забрането\s+му\s+е|е\s+должен\s+да|е\s+должна\s+да|"
                   r"е\s+должно\s+да|се\s+должни\s+да|мора\s+да|може\s+да|смее\s+да|"
                   r"дозволено\s+е)\b", re.I),
    ),
    Field(
        "institution", "institution_ids", "conflicting_jurisdiction",
        re.compile(r"\bнадлеж(?:ен|на|но|ни)\s+(?:е|се)\s+(?P<value>"
                   r"(?:министерств\w*|агенци\w*|суд\w*|влад\w*|инспекторат\w*|"
                   r"комиси\w*|дирекци\w*|јавн\w*\s+обвинителств\w*|општин\w*)"
                   r"[^,;.\n:]{0,100})", re.I),
    ),
    Field(
        "sanction", "sanction", "sanction_conflict",
        re.compile(r"\b(?:глоба|парична\s+казна|казна)\s+во\s+износ\s+од\s+"
                   r"(?P<value>\d[\d., ]*(?:\s+до\s+\d[\d., ]*)?\s+(?:денари?|евра))\b", re.I),
    ),
    Field(
        "condition", "conditions", "contradictory_requirement",
        re.compile(r"(?P<value>,?\s+(?:само\s+)?(?:ако|под\s+услов\s+да)\s+[^;.\n]+)"
                   r"(?=[;.\n]|$)", re.I), can_be_absent=True,
    ),
    Field(
        "exception", "exceptions", "conflicting_exception",
        re.compile(r"(?P<value>,?\s+(?:освен\s+ако|со\s+исклучок\s+на|по\s+исклучок)\s+[^;.\n]+)"
                   r"(?=[;.\n]|$)", re.I), can_be_absent=True,
    ),
    Field(
        "territory", "territory", "territorial_scope_conflict",
        re.compile(r"\b(?:на\s+територијата\s+на|во\s+подрачјето\s+на)\s+"
                   r"(?P<value>[^,;.\n]+)", re.I),
    ),
    Field(
        "eligible_persons", "subject", "personal_scope_conflict",
        re.compile(r"\b(?:се\s+применува\s+само\s+на|се\s+однесува\s+само\s+на|право\s+имаат\s+само)\s+"
                   r"(?P<value>[^,;.\n]+)", re.I),
    ),
    Field(
        "material_scope", "object.normalized", "material_scope_conflict",
        re.compile(r"\b(?:овој\s+пропис\s+се\s+применува\s+за|овој\s+закон\s+се\s+применува\s+за)\s+"
                   r"(?P<value>[^,;.\n]+)", re.I),
    ),
    Field(
        "procedure_order", "procedure", "incompatible_procedure",
        re.compile(r"\b(?P<value>пред|по)\s+(?=(?:поднесувањето|донесувањето|објавувањето|"
                   r"доставувањето|завршувањето|одобрувањето)\b)", re.I),
    ),
    Field(
        "effective_date", "time", "conflicting_effective_date",
        re.compile(r"\b(?:влегува\s+во\s+сила\s+на|се\s+применува\s+од)\s+"
                   r"(?P<value>\d{1,2}\.?\s+[^\W\d_]+\s+\d{4}(?:\s+година)?)", re.I),
    ),
    Field(
        "reference", "reference", "cross_reference_conflict",
        re.compile(r"\b(?:согласно|утврден[аои]?\s+во|предвиден[аои]?\s+во)\s+член(?:от)?\s+"
                   r"(?P<value>\d+(?:[-‐‑–]?[а-шa-z])?)(?!\w)", re.I),
    ),
    Field(
        "interpretation", "interpretation", "literal_purposive_conflict",
        re.compile(r"\bсе\s+толкува\s+(?P<value>буквално|според\s+целта|телеолошки|"
                   r"рестриктивно|екстензивно)\b", re.I),
    ),
    Field(
        "numeric_threshold", "numeric_signature", "threshold_definition_conflict",
        re.compile(r"\b(?:најмалку|најмногу|повеќе\s+од|помалку\s+од)\s+"
                   r"(?P<value>\d+(?:[.,]\d+)?)\s+(?=(?:проценти|бодови|членови|лица|гласови)\b|%)", re.I),
    ),
)
DEFINITION = re.compile(
    r"^[„“\"«](?P<term>[^“”\"»]{3,110})[“”\"»]\s+(?:е|се|означува|значи|"
    r"подразбира|се\s+смета)\s+(?P<value>[^;]+)", re.I,
)
PROHIBITIVE_MODAL = {"не е дозволено", "не смее да", "не може да", "забрането е", "забрането му е"}


def facts_for_quote(article: str, quote: str, include_absent: bool = False) -> Iterator[NormFact]:
    definition = DEFINITION.match(quote)
    if definition:
        term = normalized_text(definition["term"])
        yield NormFact(article, quote, "definition", "definition", "term_definition_conflict", definition["value"], term)
    for field in FIELDS:
        matches = list(field.pattern.finditer(quote))
        if len(matches) == 1:
            match = matches[0]
            # "Освен ако" marks an exception, not a separate qualifying condition.
            if field.name == "condition" and quote[:match.start("value")].rstrip().lower().endswith("освен"):
                continue
            context = normalized_text(quote[:match.start("value")] + " " + quote[match.end("value"):])
            value = match["value"].strip(" ,")
            if field.name == "institution":
                context = re.sub(r"\bнадлеж(?:ен|на|но|ни) (?:е|се)\b", "", context).strip()
        elif not matches and field.can_be_absent and include_absent:
            context = normalized_text(quote)
            value = ""
        else:
            continue
        if len(context.split()) >= field.minimum_words:
            yield NormFact(article, quote, field.name, field.slot, field.kind, value, context)


TEMPORAL_TYPES = (
    ("statute_of_limitations_conflict", r"застар(?:ува\w*|еност\w*)\b"),
    ("transitional_period_conflict", r"\bпреоден период\b"),
    ("grace_period_conflict", r"\b(?:грејс период|дополнителен рок за исправка)\b"),
    ("waiting_period_conflict", r"\bпериод на чекање\b"),
    ("notice_period_conflict", r"\b(?:отказен рок|рок за претходно известување)\b"),
    ("renewal_conflict", r"\bрок за (?:обновување|продолжување)\b"),
    ("suspension_period_conflict", r"\bрок на суспензија\b"),
    ("expiration_conflict", r"\b(?:истекот на рокот за важност|истекот на важноста)\b"),
    ("validity_period_conflict", r"\b(?:рок на важност|период на важност)\b"),
    ("implementation_timeline_conflict", r"\bрок за спроведување\b"),
    ("review_cycle_conflict", r"\b(?:редовно преиспитување|периодичен преглед)\b"),
)
PROCEDURAL_TYPES = (
    ("dispute_resolution_conflict", r"\b(?:решавање на спорот|медијациј\w*)\b"),
    ("appeal_procedure_conflict", r"\bжалб\w*\b"),
    ("complaint_procedure_conflict", r"\bприговор\w*\b"),
    ("registration_procedure_conflict", r"\b(?:регистрациј\w*|упис\w*)\b"),
    ("notification_procedure_conflict", r"\b(?:известувањ\w*|известува)\b"),
    ("consultation_procedure_conflict", r"\bконсултациј\w*\b"),
    ("hearing_procedure_conflict", r"\b(?:сослушувањ\w*|расправ\w*)\b"),
    ("investigation_procedure_conflict", r"\bистрага\b"),
    ("inspection_procedure_conflict", r"\bинспекциски надзор\b"),
    ("audit_procedure_conflict", r"\bревизиј\w*\b"),
    ("application_procedure_conflict", r"\bподнесувањето на барањето\b"),
    ("approval_procedure_conflict", r"\b(?:одобрувањ\w*|одобрени\w*)\b"),
    ("decision_procedure_conflict", r"\bдонесувањето на одлуката\b"),
    ("enforcement_procedure_conflict", r"\bпостапката за извршување\b"),
    ("remediation_procedure_conflict", r"\bотстранување на неправилностите\b"),
)


def specific_type(context: str, patterns: tuple[tuple[str, str], ...], default: str) -> str:
    # Multiple procedures in one clause are ambiguous, so keep the general type.
    hits = [kind for kind, expression in patterns if re.search(expression, context)]
    return hits[0] if len(hits) == 1 else default


INSTITUTION_FORMS = {
    "агенцијата": "агенција", "министерството": "министерство", "судот": "суд",
    "владата": "влада", "комисијата": "комисија", "дирекцијата": "дирекција",
    "инспекторатот": "инспекторат", "општината": "општина",
}


def comparable_value(fact: NormFact) -> str:
    value = normalized_text(fact.value)
    if fact.field == "institution":
        head, sep, rest = value.partition(" ")
        return INSTITUTION_FORMS.get(head, head) + sep + rest
    if fact.field == "condition":
        return re.sub(r"^под услов да ", "ако ", value)
    return value


def conflict_kind(proposal: NormFact, reference: NormFact) -> str | None:
    if (proposal.field, proposal.context) != (reference.field, reference.context):
        return None
    left = comparable_value(proposal)
    right = comparable_value(reference)
    if proposal.field == "sanction":
        grouping = r"(?<=\d)[. ,](?=\d{3}\b)"
        left = normalized_text(re.sub(grouping, "", proposal.value))
        right = normalized_text(re.sub(grouping, "", reference.value))
    if left == right:
        return None
    if proposal.field == "modality":
        if (left in PROHIBITIVE_MODAL) == (right in PROHIBITIVE_MODAL):
            return None
        positive = right if left in PROHIBITIVE_MODAL else left
        return "contradictory_permission" if positive in {"може да", "смее да", "дозволено е"} else "contradictory_obligation"
    if proposal.field == "interpretation":
        if {left, right} <= {"според целта", "телеолошки"}:
            return None
        if {left, right} == {"рестриктивно", "екстензивно"}:
            return "narrow_broad_conflict"
        if "буквално" not in {left, right} or not ({left, right} & {"според целта", "телеолошки"}):
            return None
    if proposal.field == "sanction" and left.split()[-1:] != right.split()[-1:]:
        return None
    if proposal.field == "procedure_order":
        return specific_type(proposal.context, PROCEDURAL_TYPES, proposal.kind)
    return proposal.kind
