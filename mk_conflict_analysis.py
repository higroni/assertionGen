"""Local Macedonian article retrieval and conflict analysis."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date
import json
from pathlib import Path
import re
import sqlite3

from mk_conflict_rules import (
    PROCEDURAL_TYPES, TEMPORAL_TYPES, conflict_kind, facts_for_quote,
    normalized_text, provision_quotes, specific_type,
)


from mk_formal_review import formal_findings
from mk_legal_context import (
    STOP_WORDS, concept_queries, disjoint_audit_scope, draft_contrasts, matching_reference, prefix_query,
)

ALGORITHM_VERSION = "mk-local-conflicts-v11"
ARTICLE_HEADER = re.compile(
    r"(?im)^[ \t]*(?:#{1,6}[ \t]+)?(?:Член|Član|Clan)[ \t]+"
    r"(?P<number>\d+(?:[-‐‑–]?[а-шѓќѕјљњџa-z])?)(?!\w)[ \t]*\.?(?=[ \t]|$)"
)
UNIT = {
    "ден": "day", "дена": "day", "дни": "day", "dan": "day", "dana": "day", "den": "day", "dena": "day",
    "час": "hour", "часа": "hour", "часови": "hour", "часова": "hour", "čas": "hour", "časa": "hour",
    "časova": "hour", "cas": "hour", "casa": "hour", "casova": "hour",
    "минута": "minute", "минути": "minute", "minut": "minute", "minuta": "minute", "minuti": "minute",
    "месец": "month", "месеци": "month", "месеца": "month", "mesec": "month", "meseca": "month", "meseci": "month",
    "година": "year", "години": "year", "godina": "year", "godine": "year", "godini": "year",
}
FIXED_UNIT_MINUTES = {"hour": 60, "minute": 1}
AMOUNT_WORDS = {
    "еден": 1, "една": 1, "едно": 1, "два": 2, "две": 2, "три": 3, "четири": 4, "пет": 5,
    "шест": 6, "седум": 7, "осум": 8, "девет": 9, "десет": 10,
    "eden": 1, "edna": 1, "edno": 1, "jedan": 1, "jedna": 1, "jedno": 1, "dva": 2, "dve": 2, "tri": 3,
}
MODIFIERS = {
    "работен": "working", "работни": "working", "radni": "working", "radnih": "working", "rabotni": "working",
    "календарски": "calendar", "kalendarski": "calendar", "kalendarskih": "calendar",
}
BOUND_PREFIXES = {
    "најдоцна во рок од": "maximum",
    "во рок од": "maximum",
    "не подоцна од": "maximum",
    "најдоцна до": "maximum",
    "u roku od": "maximum",
    "vo rok od": "maximum",
    "не порано од": "minimum",
    "најрано по истекот на": "minimum",
    "најмалку": "minimum",
    "најмногу": "maximum",
}
AMOUNT_PATTERN = rf"\d{{1,4}}|{'|'.join(AMOUNT_WORDS)}"
DEADLINE = re.compile(
    rf"\b(?P<bound>{'|'.join(prefix.replace(' ', r'\s+') for prefix in BOUND_PREFIXES)})"
    rf"\s+(?P<amount>{AMOUNT_PATTERN})(?:\s*\(\s*(?P<confirmation>{AMOUNT_PATTERN})\s*\))?"
    rf"(?:\s+(?:до|do)\s+(?P<range_end>{AMOUNT_PATTERN}))?\s+"
    rf"(?:(?P<modifier>{'|'.join(MODIFIERS)})\s+)?(?P<unit>{'|'.join(UNIT)})\b",
    re.IGNORECASE,
)
START_EVENT = re.compile(
    r"(?P<relation>пред|по|сметано\s+од|од\s+денот\s+на|од)\s+"
    r"(?P<event>поднесувањ(?:е|ето)|прием(?:от)?|примањ(?:е|ето)|"
    r"објавувањ(?:е|ето)|доставувањ(?:е|ето)|донесувањ(?:е|ето)|"
    r"известувањ(?:е|ето)|потпишувањ(?:е|ето)|добивањ(?:е|ето)|"
    r"завршувањ(?:е|ето)|започнувањ(?:е|ето)|врачувањ(?:е|ето))"
    r"\s+на\s+(?:(?P<qualifier>привременото|конечното|писменото|"
    r"привремената|конечната|писмената)\s+)?"
    r"(?P<object>барањ(?:е|ето)|одлук(?:а|ата)|решени(?:е|ето)|пријав(?:а|ата)|"
    r"контрол(?:а|ата)|известувањ(?:е|ето)|документ(?:от)?|пропис(?:от)?|договор(?:от)?)\b",
    re.IGNORECASE,
)
CAPTION = re.compile(r"(?i)^(?:жалба|извештај на (?:техничкиот|технички) експерт)$")
EVENT_ALIASES = {
    "примање": "прием", "примањето": "прием", "приемот": "прием",
    "поднесувањето": "поднесување", "објавувањето": "објавување",
    "доставувањето": "доставување", "донесувањето": "донесување",
    "известувањето": "известување", "потпишувањето": "потпишување",
    "барањето": "барање", "одлуката": "одлука", "решението": "решение",
    "документот": "документ", "прописот": "пропис", "договорот": "договор",
    "добивањето": "добивање", "завршувањето": "завршување", "започнувањето": "започнување",
    "врачувањето": "врачување", "пријавата": "пријава", "контролата": "контрола",
}
PARAPHRASES = (
    (re.compile(r"\bелектронски (?:пат|начин)\b"), "електронски начин"),
    (re.compile(r"\b(?:исправка|корекција)\b"), "исправка"),
)
RETRIEVAL_VOLATILE = {"електронски", "пат", "начин", "исправка", "корекција"}
AMENDMENT = re.compile(r"\bза\s+(?:изменување|дополнување|измена)\b", re.IGNORECASE)
DEADLINE_REASON = "Identical wording around the deadline, with a different number."
DEADLINE_UNIT_REASON = "The deadline units differ. Check their calculation from the relevant date."
DEADLINE_MODIFIER_REASON = "The deadline uses a different type of day or time unit. Check how the deadline is calculated."
DEADLINE_EVENT_REASON = "The deadlines start from different events or run in different directions."
DEADLINE_BOUND_REASON = "The provisions use different lower or upper time limits."
DEADLINE_PARAPHRASE_REASON = "The wording is comparable after normalizing known synonyms. Check the different deadlines."
AMENDMENT_REASON = "The proposal is labelled as an amendment and changes the deadline."
VERSION_REASON = "The source text is not consolidated. Check the applicable version before drawing a conclusion."
FIELD_REASON = "The comparable wording has a different value. Check whether both provisions govern the same case."
FIELD_AMENDMENT_REASON = "The proposal is labelled as an amendment. Check the change against the source provision."
HIERARCHY_REASON = "A possible contradiction was found against a constitutional provision. Legal review is required."
CONTRAST_REASON = "The provisions prescribe incompatible requirements for the same procedure."
REGISTRY = Path(__file__).resolve().parent / "conflict_type_suite" / "conflict_type_registry.json"
SUPPORTED_TYPES = frozenset({
    "deadline_conflict", "contradictory_permission", "contradictory_obligation", "conflicting_jurisdiction",
    "sanction_conflict", "contradictory_requirement", "conflicting_exception", "territorial_scope_conflict",
    "personal_scope_conflict", "material_scope_conflict", "incompatible_procedure", "conflicting_effective_date",
    "cross_reference_conflict", "literal_purposive_conflict", "narrow_broad_conflict", "threshold_definition_conflict",
    "term_definition_conflict", "constitutional_violation",
    *(kind for kind, _ in TEMPORAL_TYPES),
    *(kind for kind, _ in PROCEDURAL_TYPES),
})


@dataclass(frozen=True)
class DeadlineFact:
    article: str
    quote: str
    deadline: str
    amount: int
    lower_amount: int | None
    unit: str
    modifier: str
    bound: str
    event_key: tuple[str, str, str] | None
    event_text: str
    context: str
    comparable_context: str
    retrieval_context: str


def article_sections(text: str) -> Iterator[tuple[str, int, int, str]]:
    matches = list(ARTICLE_HEADER.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        yield match["number"], match.start(), end, text[match.end():end].strip()


def read_amount(value: str) -> int:
    value = value.casefold()
    return int(value) if value.isdecimal() else AMOUNT_WORDS[value]


def parse_event(event: re.Match[str]) -> tuple[str, str, str]:
    relation, kind, entity = (normalized_text(event[key]) for key in ("relation", "event", "object"))
    qualifier = normalized_text(event["qualifier"] or "")
    return (
        {"пред": "before", "по": "after"}.get(relation, "from"),
        EVENT_ALIASES.get(kind, kind),
        " ".join(part for part in (qualifier, EVENT_ALIASES.get(entity, entity)) if part),
    )


def deadline_facts(article: str, text: str) -> Iterator[DeadlineFact]:
    for sentence in provision_quotes(text):
        headline, line_break, body = sentence.partition("\n")
        if line_break and CAPTION.fullmatch(headline.strip()) and body.strip():
            sentence = body.strip()
        matches = list(DEADLINE.finditer(sentence))
        if len(matches) != 1:
            continue
        deadline = matches[0]
        amount = read_amount(deadline["amount"])
        if deadline["confirmation"] and read_amount(deadline["confirmation"]) != amount:
            continue
        prefix = normalized_text(deadline["bound"])
        bound = BOUND_PREFIXES[prefix]
        lower_amount = None
        if deadline["range_end"]:
            lower_amount, amount = amount, read_amount(deadline["range_end"])
            if lower_amount > amount:
                continue
            bound = "range"

        before, after = sentence[:deadline.start()], sentence[deadline.end():]
        trailing = START_EVENT.match(after.lstrip())
        leading = START_EVENT.match(before)
        if leading and before[leading.end():].strip(" ,\t\r\n"):
            leading = None
        if trailing and leading:
            continue
        event = trailing or leading
        # A standalone "at least" can describe age, eligibility or a minimum sanction.
        if prefix in {"најмалку", "најмногу"} and not event:
            continue
        event_key = parse_event(event) if event else None
        event_text = event[0] if event else ""
        if trailing:
            after = after.lstrip()[trailing.end():]
        elif leading:
            before = before[leading.end():]

        context = normalized_text(before + " " + after)
        if len(context.split()) < 8:
            continue
        comparable = context
        for pattern, canonical in PARAPHRASES:
            comparable = pattern.sub(canonical, comparable)
        # Full text still gates the comparison even when retrieval omits a qualification.
        search_base = re.split(r"\b(?:само ако|под услов да|освен ако)\b", comparable, maxsplit=1)[0]
        retrieval = " ".join(word for word in search_base.split() if word not in RETRIEVAL_VOLATILE)
        modifier = (deadline["modifier"] or "").casefold()
        yield DeadlineFact(
            article, sentence, re.sub(r"\s+", " ", deadline[0]), amount, lower_amount,
            UNIT[deadline["unit"].casefold()], MODIFIERS.get(modifier, ""),
            bound, event_key, event_text, context, comparable, retrieval or context,
        )


def comparable_amounts(fact: DeadlineFact) -> tuple[int | None, int]:
    multiplier = FIXED_UNIT_MINUTES.get(fact.unit, 1)
    return (
        fact.lower_amount * multiplier if fact.lower_amount is not None else None,
        fact.amount * multiplier,
    )

REFERENCE_SELECT = """
    SELECT u.id, u.act_id, u.article_num, u.act_title, u.markdown, u.source_url,
           a.official_url, d.status
    FROM corpus_units u
    JOIN corpus_acts a ON a.act_id = u.act_id
    JOIN documents d ON d.doc_id = u.act_id
"""
ACTIVE_REFERENCE = """
    u.article_num IS NOT NULL AND d.valid_from <= ?
    AND (d.valid_to IS NULL OR d.valid_to > ?)
    AND d.status IN ('in force', 'amended, not consolidated',
                     'corrected, not consolidated', 'cited later, not consolidated')
"""


def query_reference_rows(con, query, as_of, limit, *, act_id=None):
    act_filter = "AND u.act_id = ?" if act_id is not None else ""
    params = (query, as_of, as_of, act_id, limit) if act_id is not None else (query, as_of, as_of, limit)
    return con.execute(
        f"""{REFERENCE_SELECT}
        JOIN corpus_units_fts ON corpus_units_fts.rowid = u.id
        WHERE corpus_units_fts MATCH ? AND {ACTIVE_REFERENCE} {act_filter}
        ORDER BY bm25(corpus_units_fts, 1.7, 1.3, 1.0), u.source_file LIMIT ?""",
        params,
    ).fetchall()


def references_by_id(con, ids, as_of):
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    rows = con.execute(
        f"""{REFERENCE_SELECT}
             WHERE {ACTIVE_REFERENCE} AND u.id IN ({placeholders})""",
        (as_of, as_of, *ids),
    )
    found = {row["id"]: row for row in rows}
    return [found[row_id] for row_id in ids if row_id in found]


def candidate_terms(text, length):
    return {word[:length] for word in normalized_text(text).split()
            if len(word) >= 5 and word.isalpha() and word not in STOP_WORDS
            and not word.startswith(("закон", "предлог"))}


def law_title_index(con, as_of):
    laws = []
    sql = """SELECT d.doc_id, d.title FROM documents d JOIN corpus_acts a ON a.act_id=d.doc_id
             WHERE a.kind LIKE 'zakon%' AND d.title IS NOT NULL AND d.valid_from <= ?
             AND (d.valid_to IS NULL OR d.valid_to > ?)
             AND d.status IN ('in force', 'amended, not consolidated',
                              'corrected, not consolidated', 'cited later, not consolidated')
             ORDER BY d.doc_id"""
    for act, title in con.execute(sql, (as_of, as_of)):
        title = normalized_text(title)
        if not re.search(r"\b(?:изменување|дополнување|измена)\b", title):
            terms = candidate_terms(title, 5)
            if terms:
                laws.append((act, title, terms))
    return laws, Counter(term for _, _, terms in laws for term in terms)


EXPLICIT_LAW_ARTICLE = re.compile(
    r"\bчлен(?:от)?\s+(\d+)\s+(?:став\s+\d+\s+)?од\s+"
    r"[„“\"]?закон(?:от)?\s+([^.\n,;:()„“\"]+)", re.IGNORECASE,
)


def explicit_law_references(con, body, as_of, laws):
    matches = {}
    for article, title in EXPLICIT_LAW_ARTICLE.findall(body):
        key = "закон " + normalized_text(title)
        for act, indexed_title, _ in laws:
            if indexed_title == key:
                rows = con.execute(
                    f"""{REFERENCE_SELECT} WHERE {ACTIVE_REFERENCE}
                    AND u.act_id = ? AND u.article_num = ? ORDER BY u.source_file""",
                    (as_of, as_of, act, article),
                )
                matches.update((row["source_url"], row) for row in rows)
    return list(matches.values())


def law_candidates(con, body, scope, as_of, title_index):
    laws, frequencies = title_index
    body_terms, scope_terms = candidate_terms(body, 5), candidate_terms(scope, 5)
    query = ranked_article_query(body, "")
    if not query:
        return []
    ranked_laws = []
    for act, title, terms in laws:
        matches = terms & (body_terms | scope_terms)
        if len(matches) < min(2, len(terms)):
            continue
        score = sum((2 * (word in body_terms) + (word in scope_terms)) / frequencies[word] ** 0.5
                    for word in sorted(matches)) / len(terms) ** 0.5
        ranked_laws.append((score, act, title))
    chosen = sorted(ranked_laws, reverse=True)[:4]
    return interleave_candidates(*(query_reference_rows(con, query, as_of, 5, act_id=act)
                                  for _, act, _ in chosen))


def interleave_candidates(*lists):
    from itertools import zip_longest

    rows = (row for layer in zip_longest(*lists) for row in layer if row is not None)
    return list({row["source_url"]: row for row in rows}.values())


def find_reference_rows(con: sqlite3.Connection, context: str, as_of: str, *, definition: bool = False) -> list[sqlite3.Row]:
    terms = dict.fromkeys(word for word in context.split() if len(word) >= 4 and not word.isnumeric())
    ranked_terms = sorted(terms, key=len, reverse=True)
    if definition:
        query = f'"{context}"'
    elif ranked_terms:
        query = " AND ".join(f'"{word}"' for word in ranked_terms[:5])
    else:
        return []
    return query_reference_rows(con, query, as_of, 50)


def article_queries(text: str) -> Iterator[str]:
    yield from concept_queries(text)
    for quote in provision_quotes(text):
        terms = dict.fromkeys(
            word for word in normalized_text(quote).split()
            if len(word) >= 6 and word.isalpha() and word not in STOP_WORDS
        )
        anchors = sorted(terms, key=len, reverse=True)[:4]
        if len(anchors) >= 3:
            # One required anchor from each group keeps the fallback narrower than an OR over the article.
            yield prefix_query((tuple(word[:-2] for word in anchors[:2]), tuple(word[:-2] for word in anchors[2:])))


def ranked_article_query(body: str, scope: str) -> str:
    def prefixes(text, limit):
        words = normalized_text(text).split()
        return list(dict.fromkeys(word[:7] for word in words
                                  if len(word) >= 5 and word.isalpha() and word not in STOP_WORDS))[:limit]

    terms = prefixes(body, 20)
    if len(terms) < 2:
        return ""
    body_query = " OR ".join(f'"{term}"*' for term in terms)
    title_terms = prefixes(scope, 18)
    if not title_terms:
        return f"markdown : ({body_query})"
    title_query = " OR ".join(f'"{term}"*' for term in title_terms)
    # Body overlap is mandatory. Title overlap contributes additional BM25 weight.
    return f"markdown : ({body_query}) OR (markdown : ({body_query}) AND act_title : ({title_query}))"


# The two civil-register procedures share a trigger but have different objects.
REGISTRATION_ACTIONS = {
    "birth": re.compile(r"\b(?:пријав\w* за раѓање\w*|раѓање\w* на дете\w*[^.]{0,40}\bсе пријав\w*)\b"),
    "name": re.compile(r"\bлично\w* име\b"),
}
BIRTH_DEADLINE = re.compile(
    rf"(?:(?P<limit>во рок од|најдоцна(?: во рок од)?)\s+)?"
    rf"(?P<number>{AMOUNT_PATTERN})\s+(?:(?:календарски)\s+)?"
    r"(?P<unit>ден|дена|дни|месец|месеца|месеци)\s+"
    r"(?:(?P<after>по)|од)\s+(?:денот на\s+)?раѓањето\b"
)


def registration_deadlines(text):
    for quote in provision_quotes(text):
        normalized = normalized_text(quote)
        if re.search(r"\b(?:мртв\w*|извешта\w*|освен|доколку|ако)\b", normalized):
            continue
        for match in BIRTH_DEADLINE.finditer(normalized):
            action = normalized[:match.start()]
            if not re.search(r"\bпријав\w*\b", action):
                continue
            topics = [name for name, pattern in REGISTRATION_ACTIONS.items() if pattern.search(action)]
            if len(topics) != 1:
                continue
            if not match["limit"] and not (match["after"] and "се смета за навремена" in normalized[match.end():]):
                continue
            if match["limit"] and match["after"]:
                continue
            n = read_amount(match["number"])
            interval = (28 * n, 31 * n) if match["unit"].startswith("месец") else (n, n)
            yield topics[0], quote, match[0], interval


def registration_findings(body, rows):
    proposed = list(registration_deadlines(body))
    if not proposed:
        return
    for row in rows:
        if normalized_text(row["act_title"]) != "закон за матичната евиденција":
            continue
        for topic, quote, duration, interval in proposed:
            for ref_topic, ref_quote, ref_duration, ref_interval in registration_deadlines(row["markdown"]):
                if topic != ref_topic or interval == ref_interval or interval[1] <= ref_interval[0]:
                    continue
                yield {
                    "final_status": "needs_verifier",
                    "final_source": "rule",
                    "rule_result": {
                        "rule_id": "MK_DEADLINE_REGISTRATION",
                        "conflict_type": "deadline_conflict",
                        "reason": (DEADLINE_UNIT_REASON if interval[0] <= ref_interval[1] else
                                   "The draft accepts a filing after the source deadline for the same registration."),
                        "slot_diffs": [{"slot": "deadline_text", "proposal": duration, "existing": ref_duration}],
                    },
                    "existing_source": {
                        "doc_id": row["act_id"], "title": row["act_title"], "article_num": row["article_num"],
                        "source_path": row["source_url"], "official_url": row["official_url"],
                        "corpus_status": row["status"],
                    },
                    "evidence": {"proposal_quote": quote, "existing_quote": ref_quote},
                }


def incompatible_scope(article: str, draft_body: dict[str, str], row: sqlite3.Row, quote: str) -> bool:
    return disjoint_audit_scope(draft_body.get(article, ""), row["act_title"] + " " + row["markdown"], quote)


def analyze_conflicts(
    database: Path, text: str, *, include_formal: bool = True,
    reference_pool: dict[str, list[sqlite3.Row]] | None = None,
    scoped_retrieval: bool = False,
    semantic_search: Callable[[str], list[int]] | None = None,
    contextual_retrieval: bool = False,
    candidate_observer: Callable[[str, list[sqlite3.Row]], None] | None = None,
) -> dict:
    sections = list(article_sections(text))
    article_counts = {}
    for article, _, _, _ in sections:
        article_counts[article] = article_counts.get(article, 0) + 1
    draft_body = {article: body for article, _, _, body in sections if article_counts[article] == 1}
    facts = [fact for article, _, _, body in sections for fact in deadline_facts(article, body)]
    preamble = text[:sections[0][1]] if sections else text
    amendment = bool(AMENDMENT.search(preamble))
    cases: list[dict] = []
    norm_facts = [
        fact for article, _, _, body in sections for quote in provision_quotes(body)
        for fact in facts_for_quote(article, quote, include_absent=True)
    ]
    uri = f"{database.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as con:
        con.row_factory = sqlite3.Row
        metadata = {
            key: json.loads(value)
            for key, value in con.execute(
                "SELECT key, value FROM meta WHERE key IN ('jurisdiction', 'source_commit', 'source_as_of', 'source_supplement')"
            )
        }
        if metadata.get("jurisdiction") != "MK":
            raise ValueError("Expected a Macedonian reference corpus.")
        source_as_of = metadata.get("source_as_of") or ""
        as_of = date.fromisoformat(source_as_of[:10]).isoformat()

        retrieval_cache: dict[tuple[str, bool], list[sqlite3.Row]] = {}
        fallback_cache: dict[str, list[sqlite3.Row]] = {}
        supplemental: dict[str, list[sqlite3.Row]] = {}
        reference_cache = {}

        def retrieve(article: str, context: str, definition: bool = False) -> list[sqlite3.Row]:
            if reference_pool is not None:
                return reference_pool.get(article, [])
            key = (context, definition)
            if key not in retrieval_cache:
                retrieval_cache[key] = find_reference_rows(con, context, as_of, definition=definition)
            rows = retrieval_cache[key]
            if candidate_observer:
                candidate_observer(article, rows)
            return rows

        # Run supplemental retrieval once per article and reuse the results for comparison.
        scope = preamble + " " + (sections[0][3] if sections else "")
        semantic_context = " ".join(preamble.split())[:170]
        if sections:
            semantic_context += " " + " ".join(sections[0][3].split())[:220]
        titles = law_title_index(con, as_of) if scoped_retrieval else None
        contrasts = {article: list(draft_contrasts(body, scope)) for article, body in draft_body.items()}
        for article, _, _, body in sections:
            if reference_pool is not None:
                supplemental[article] = reference_pool.get(article, [])
                continue
            rows_by_source = {}
            for query in dict.fromkeys(article_queries(body)):
                if query not in fallback_cache:
                    fallback_cache[query] = query_reference_rows(con, query, as_of, 20)
                rows_by_source.update((row["source_url"], row) for row in fallback_cache[query])
            broad = ranked_article_query(body, scope)
            if broad:
                if broad not in fallback_cache:
                    fallback_cache[broad] = query_reference_rows(con, broad, as_of, 20)
                # Keep the strongest original matches, then surface BM25 alternatives.
                original = list(rows_by_source.values())
                rows_by_source = {row["source_url"]: row for row in
                                  [*original[:2], *fallback_cache[broad], *original]}
            rows = list(rows_by_source.values())
            scoped = law_candidates(con, body, scope, as_of, titles) if titles else []
            semantic = references_by_id(con, semantic_search(body), as_of)[:20] if semantic_search else []
            anchored = []
            for rule, proposal in contrasts.get(article, ()):
                if rule.anchor_terms:
                    query = "markdown : (" + prefix_query(tuple((term,) for term in rule.anchor_terms)) + ")"
                    if query not in fallback_cache:
                        fallback_cache[query] = query_reference_rows(con, query, as_of, 30)
                    anchored.extend(row for row in fallback_cache[query]
                                    if matching_reference(rule, row["act_title"], row["markdown"], proposal))
            explicit = explicit_law_references(con, body, as_of, titles[0]) if titles else []
            supplemental[article] = interleave_candidates(explicit, anchored, interleave_candidates(rows, scoped, semantic))
            if contextual_retrieval and semantic_search and body.strip() and semantic_context.strip():
                contextual = references_by_id(con, semantic_search(body + " " + semantic_context), as_of)[:12]
                current = supplemental[article]
                supplemental[article] = interleave_candidates(
                    current[:4] + interleave_candidates(current[4:], contextual)
                )
            if candidate_observer and supplemental[article]:
                candidate_observer(article, supplemental[article])

        for index, fact in enumerate(facts, start=1):
            findings = []
            for row in retrieve(fact.article, fact.retrieval_context):
                if incompatible_scope(fact.article, draft_body, row, fact.quote):
                    continue
                for reference in deadline_facts(row["article_num"], row["markdown"]):
                    if fact.comparable_context != reference.comparable_context:
                        continue
                    if (fact.event_key is None) != (reference.event_key is None):
                        continue
                    same_event = fact.event_key == reference.event_key
                    same_bound = fact.bound == reference.bound
                    same_wording = fact.context == reference.context
                    same_unit = fact.unit == reference.unit
                    same_modifier = fact.modifier == reference.modifier
                    compatible_units = same_unit or (fact.unit in FIXED_UNIT_MINUTES and reference.unit in FIXED_UNIT_MINUTES)
                    same_amount = compatible_units and comparable_amounts(fact) == comparable_amounts(reference)
                    if same_event and same_bound and same_modifier and same_amount:
                        continue
                    verified_version = row["status"] == "in force"
                    if amendment:
                        reason = AMENDMENT_REASON
                    elif not verified_version:
                        reason = VERSION_REASON
                    elif not same_event:
                        reason = DEADLINE_EVENT_REASON
                    elif not same_bound:
                        reason = DEADLINE_BOUND_REASON
                    elif not same_unit:
                        reason = DEADLINE_UNIT_REASON
                    elif not same_modifier:
                        reason = DEADLINE_MODIFIER_REASON
                    elif not same_wording:
                        reason = DEADLINE_PARAPHRASE_REASON
                    else:
                        reason = DEADLINE_REASON
                    strong_match = (
                        verified_version and not amendment and same_unit and same_modifier
                        and same_event and same_bound and same_wording
                    )
                    deadline_diff = {
                        "slot": "deadline_text", "proposal": fact.deadline, "existing": reference.deadline,
                    }
                    differences = [deadline_diff]
                    if not same_event:
                        differences.append({
                            "slot": "deadline_start_event", "proposal": fact.event_text, "existing": reference.event_text,
                        })
                    finding_type = (
                        "proposed_deadline_change"
                        if amendment else specific_type(fact.context, TEMPORAL_TYPES, "deadline_conflict")
                    )
                    findings.append({
                        "final_status": "conflict" if strong_match else "needs_verifier",
                        "final_source": "rule",
                        "rank": len(findings) + 1,
                        "rule_result": {
                            "rule_id": "MK_DEADLINE_001",
                            "conflict_type": finding_type,
                            "reason": reason,
                            "slot_diffs": differences,
                        },
                        "existing_source": {
                            "doc_id": row["act_id"], "title": row["act_title"], "article_num": row["article_num"],
                            "source_path": row["source_url"], "official_url": row["official_url"],
                            "corpus_status": row["status"],
                        },
                        "evidence": {"proposal_quote": fact.quote, "existing_quote": reference.quote},
                    })
                    break
            cases.append({
                "proposal_assertion_id": f"mk-deadline-{index}",
                "proposal": {"article_num": fact.article},
                "findings": findings,
            })

        for index, fact in enumerate(norm_facts, start=1):
            findings = []
            for row in retrieve(fact.article, fact.context, fact.field == "definition"):
                if incompatible_scope(fact.article, draft_body, row, fact.quote):
                    continue
                cache_key = row["source_url"]
                if cache_key not in reference_cache:
                    reference_cache[cache_key] = [
                        item for quote in provision_quotes(row["markdown"])
                        for item in facts_for_quote(row["article_num"], quote, include_absent=True)
                    ]
                for reference in reference_cache[cache_key]:
                    kind = conflict_kind(fact, reference)
                    if kind is None:
                        continue
                    reason = FIELD_REASON
                    if amendment:
                        reason = FIELD_AMENDMENT_REASON
                    elif row["status"] != "in force":
                        reason = VERSION_REASON
                    elif row["act_id"] == "ustav" and kind in {"contradictory_obligation", "contradictory_permission"}:
                        kind, reason = "constitutional_violation", HIERARCHY_REASON
                    findings.append({
                        "final_status": "needs_verifier",
                        "final_source": "rule",
                        "rank": len(findings) + 1,
                        "rule_result": {
                            "rule_id": f"MK_{fact.field.upper()}_001",
                            "conflict_type": kind,
                            "reason": reason,
                            "slot_diffs": [{"slot": fact.slot, "proposal": fact.value, "existing": reference.value}],
                        },
                        "existing_source": {
                            "doc_id": row["act_id"], "title": row["act_title"], "article_num": row["article_num"],
                            "source_path": row["source_url"], "official_url": row["official_url"],
                            "corpus_status": row["status"],
                        },
                        "evidence": {"proposal_quote": fact.quote, "existing_quote": reference.quote},
                    })
                    break
            if findings:
                cases.append({
                    "proposal_assertion_id": f"mk-norm-{index}",
                    "proposal": {"article_num": fact.article},
                    "findings": findings,
                })

        for article, body in draft_body.items():
            findings = list(registration_findings(body, supplemental[article]))
            for rank, finding in enumerate(findings, start=1):
                finding["rank"] = rank
            for rule, proposal in contrasts[article]:
                for row in supplemental[article]:
                    reference = matching_reference(rule, row["act_title"], row["markdown"], proposal)
                    if reference is None:
                        continue
                    verified_version = row["status"] == "in force"
                    reason = (
                        FIELD_AMENDMENT_REASON if amendment else CONTRAST_REASON if verified_version else VERSION_REASON
                    )
                    findings.append({
                        "final_status": "conflict" if verified_version and not amendment else "needs_verifier",
                        "final_source": "rule",
                        "rank": len(findings) + 1,
                        "rule_result": {
                            "rule_id": f"MK_CONTRAST_{rule.concept.upper()}",
                            "conflict_type": rule.kind,
                            "reason": reason,
                            "slot_diffs": [],
                        },
                        "existing_source": {
                            "doc_id": row["act_id"], "title": row["act_title"], "article_num": row["article_num"],
                            "source_path": row["source_url"], "official_url": row["official_url"],
                            "corpus_status": row["status"],
                        },
                        "evidence": {"proposal_quote": proposal, "existing_quote": reference},
                    })
            if findings:
                cases.append({
                    "proposal_assertion_id": f"mk-contrast-{article}",
                    "proposal": {"article_num": article},
                    "findings": findings,
                })

    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    formal = formal_findings(text, sections, check_internal_references=not amendment) if include_formal else []
    return {
        "algorithm": ALGORITHM_VERSION + ("+law" if scoped_retrieval else "") + ("+semantic" if semantic_search else "")
                     + ("+context" if semantic_search and contextual_retrieval else ""),
        "corpus": metadata,
        "summary": {
            "articles": len(sections),
            "deadline_facts": len(facts),
            "norm_facts": sum(bool(fact.value) for fact in norm_facts),
        },
        "coverage": {
            "catalog_size": len(registry),
            "implemented_types": sorted(SUPPORTED_TYPES),
            "unimplemented_types": sorted(registry.keys() - SUPPORTED_TYPES),
        },
        "proposal_assertions": [asdict(fact) for fact in [*facts, *(item for item in norm_facts if item.value)]],
        "cases": cases,
        "formal_review": {"findings": formal},
    }
