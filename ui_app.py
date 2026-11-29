#!/usr/bin/env python3
"""Local P0 web UI for proposal conflict/formal analysis.

Run:
    python ui_app.py

Open:
    http://127.0.0.1:8788/
"""

from __future__ import annotations

import atexit
import argparse
import http.client
from email import policy
from email.parser import BytesParser
import hashlib
import html
import json
import mimetypes
import os
import re
import sqlite3
import subprocess
import sys
from threading import Lock
import time
import uuid
from collections import Counter, defaultdict
from contextlib import closing
from contextvars import ContextVar
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlparse
from io import BytesIO

from mk_conflict_analysis import (
    ALGORITHM_VERSION as MK_ALGORITHM_VERSION,
    REGISTRY as MK_CONFLICT_REGISTRY,
    AMENDMENT_REASON,
    DEADLINE_REASON,
    DEADLINE_UNIT_REASON,
    DEADLINE_MODIFIER_REASON,
    DEADLINE_EVENT_REASON,
    DEADLINE_BOUND_REASON,
    DEADLINE_PARAPHRASE_REASON,
    VERSION_REASON,
    analyze_conflicts,
    FIELD_REASON,
    CONTRAST_REASON,
    FIELD_AMENDMENT_REASON,
    HIERARCHY_REASON,
    article_sections,
)
from mk_openai_review import LLM_TYPE, analyze_with_openai, credentials
from word_review import extract_plain_text, reviewed_docx

APP_DB = Path("ui_analyses.db")
RUN_ROOT = Path("ui_runs")
ASSERTION_DB = Path("legal_assertions_mk.db")
HOST = "127.0.0.1"
PORT = 8788
PAIR_STACK_SERVICE_URL = os.getenv("PAIR_STACK_SERVICE_URL", "http://127.0.0.1:8799")
PAIR_STACK_SERVICE_PROC: subprocess.Popen[str] | None = None
DESKTOP_SAVE_LOCK = Lock()
UI_LANGUAGE = ContextVar("ui_language", default="mk")
SERBIAN = json.loads(Path(__file__).with_name("ui_sr.json").read_text(encoding="utf-8"))
CORPUS_PENDING = "Македонскиот корпус сè уште не е индексиран."
ANALYSIS_PENDING = "Корпусот е индексиран. Анализата е локална и опфаќа споредба на рокови."
APP_ALGORITHM_VERSION = MK_ALGORITHM_VERSION
PROMPT_FILE = Path("prompt_assertions.txt")
DEFAULT_ANALYSIS_OPTIONS = {
    "max_rule_rank": 8,
    "timing_detail": "phase",
    "llm_scope": "candidates_only",
    "assertion_mode": "local_article_fallback",
    "char_similarity_limit": 10,
    "document_type": "proposal",
    "pair_model": "pair_score_stack_f1_with_tfidf_fallback",
    "pair_model_promote": False,
}

DOCUMENT_TYPES = {"proposal", "consolidated_test"}
ASSERTION_MODES = {"local_article_fallback", "api_assertions"}

DISPLAY_LABELS = {
    LLM_TYPE: "можен судир според LLM",
    "contradictory_permission": "спротивставена дозвола и забрана",
    "conflicting_jurisdiction": "различен надлежен орган",
    "sanction_conflict": "различна санкција",
    "contradictory_requirement": "различен услов",
    "conflicting_exception": "различен исклучок",
    "territorial_scope_conflict": "различен територијален опфат",
    "personal_scope_conflict": "различен круг на лица",
    "material_scope_conflict": "различен предметен опфат",
    "incompatible_procedure": "различен редослед на постапката",
    "conflicting_effective_date": "различен датум на влегување во сила или примена",
    "cross_reference_conflict": "различно упатување на член",
    "literal_purposive_conflict": "буквално наспроти целно толкување",
    "narrow_broad_conflict": "тесно наспроти широко толкување",
    "threshold_definition_conflict": "различен бројчен праг",
    "term_definition_conflict": "различна дефиниција на поимот",
    "constitutional_violation": "можен судир со Уставот",
    "statute_of_limitations_conflict": "различен рок на застарување",
    "transitional_period_conflict": "различен преоден период",
    "grace_period_conflict": "различен дополнителен рок",
    "waiting_period_conflict": "различен период на чекање",
    "notice_period_conflict": "различен рок за претходно известување",
    "renewal_conflict": "различен рок за обновување",
    "suspension_period_conflict": "различен рок на суспензија",
    "expiration_conflict": "различен рок за истекување",
    "validity_period_conflict": "различен период на важност",
    "implementation_timeline_conflict": "различен рок за спроведување",
    "review_cycle_conflict": "различен период за редовен преглед",
    "dispute_resolution_conflict": "различна постапка за решавање спор",
    "appeal_procedure_conflict": "различна жалбена постапка",
    "complaint_procedure_conflict": "различна постапка по приговор",
    "registration_procedure_conflict": "различна постапка за регистрација",
    "notification_procedure_conflict": "различна постапка за известување",
    "consultation_procedure_conflict": "различна постапка за консултација",
    "hearing_procedure_conflict": "различна постапка за сослушување",
    "investigation_procedure_conflict": "различна истражна постапка",
    "inspection_procedure_conflict": "различна постапка за инспекциски надзор",
    "audit_procedure_conflict": "различна ревизорска постапка",
    "application_procedure_conflict": "различна постапка за поднесување барање",
    "approval_procedure_conflict": "различна постапка за одобрување",
    "decision_procedure_conflict": "различна постапка за одлучување",
    "enforcement_procedure_conflict": "различна постапка за извршување",
    "remediation_procedure_conflict": "различна постапка за исправка",
    "territory": "територија",
    "procedure": "постапка",
    "time": "датум",
    "reference": "упатување",
    "interpretation": "толкување",
    "definition": "дефиниција",
    "conflict": "можен судир",
    "needs_verifier": "кандидат за проверка",
    "needs_review": "потребна е проверка",
    "uncertain": "неизвесно",
    "no_final_conflict": "судирот не е потврден",
    "verifier_error": "грешка при LLM проверка",
    "strong_candidate": "силен кандидат",
    "rule": "правило",
    "verifier": "LLM проверка",
    "pair_model": "модел за споредба",
    "verify": "проверка",
    "auto_final": "автоматска одлука",
    "high_precision_rule_auto_accepted": "автоматски прифатен наод со висока доверба",
    "candidate_requires_verifier": "потребна е LLM или рачна проверка",
    "verifier_conflict_passed_final_gate": "LLM го потврди судирот и наодот ја помина завршната проверка",
    "verifier_did_not_return_conflict": "LLM не го потврди судирот",
    "rule_requires_verifier": "правилото бара дополнителна проверка",
    "self_referential_implementing_deadline_different_act": "рокот за донесување пропис се однесува на друг акт",
    "applicability_score_below_0.7": "оценката на применливост е под прагот 0,7",
    "material_norm_text_changed": "суштинска промена на одредбата",
    "definition_changed": "изменета дефиниција",
    "changed_norm_subject": "изменет адресат на одредбата",
    "changed_competent_institution": "изменет надлежен орган",
    "competence_transfer": "пренесена или изменета надлежност",
    "deadline_conflict": "различен рок",
    "proposed_deadline_change": "предложена измена на рок",
    "in force": "во сила според изворот",
    "amended, not consolidated": "изменет, без пречистен текст",
    "corrected, not consolidated": "исправен, без пречистен текст",
    "cited later, not consolidated": "подоцна цитиран, без пречистен текст",
    "sanction_changed": "изменета санкција",
    "contradictory_obligation": "спротивставени обврски",
    "obligation_to_prohibition": "обврска наспроти забрана",
    "permission_to_prohibition": "дозвола наспроти забрана",
    "prohibition_to_permission": "забрана наспроти дозвола",
    "condition_removed": "отстранет услов",
    "exception_removed": "отстранет исклучок",
    "source_text": "текст на одредбата",
    "numeric_signature": "бројчени вредности",
    "text_similarity": "сличност на текстот",
    "deadline_days": "рок во денови",
    "deadline_text": "текст на рокот",
    "deadline_start_event": "почетен настан за рокот",
    "institution_ids": "институции",
    "subject": "субјект или адресат",
    "object.normalized": "предмет на одредбата",
    "norm_polarity": "вид правно дејство",
    "sanction": "санкција",
    "conditions": "услови",
    "exceptions": "исклучоци",
    "article_header_missing_period": "ознака на членот без точка",
    "article_numbering_not_starting_at_one": "нумерацијата на членовите не започнува од 1",
    "article_numbering_gap": "прескокнат број на член",
    "paragraph_numbering_gap": "прескокнат број на став",
    "item_numbering_duplicate": "повторен број на точка",
    "missing_internal_article_reference": "упатување на непостоен член",
    "article_numbering_duplicate": "повторен број на член",
    "broad_classification_under_20_articles": "широки поделби во краток пропис",
    "missing_commencement_clause": "недостига одредба за влегување во сила",
    "missing_explanatory_statement": "недостига образложение",
    "effective_date_in_past": "датумот на примена е во минатото",
    "early_commencement_requires_reasoning": "за рано влегување во сила е потребно образложение",
}

DISPLAY_TEXTS = {
    FIELD_REASON: "Споредливиот текст има различна вредност. Проверете дали двете одредби го уредуваат истиот случај.",
    CONTRAST_REASON: "Одредбите утврдуваат неспојливи барања за иста постапка.",
    FIELD_AMENDMENT_REASON: "Предлогот е означен како измена. Споредете ја измената со изворната одредба.",
    HIERARCHY_REASON: "Утврден е можен судир со уставна одредба. Потребна е правна проверка.",
    DEADLINE_REASON: "Текстот околу рокот е ист, а бројот е различен.",
    DEADLINE_UNIT_REASON: "Роковите се изразени во различни единици. Проверете како се пресметуваат од релевантниот датум.",
    DEADLINE_MODIFIER_REASON: "Роковите имаат различен вид денови или временски единици. Проверете го начинот на пресметување.",
    DEADLINE_EVENT_REASON: "Роковите почнуваат од различни настани или се бројат во различна насока.",
    DEADLINE_BOUND_REASON: "Одредбите користат различна долна или горна граница на рокот.",
    DEADLINE_PARAPHRASE_REASON: "Текстот е споредлив по усогласување на познати синоними. Проверете ги различните рокови.",
    AMENDMENT_REASON: "Предлогот е означен како измена и го менува рокот.",
    VERSION_REASON: "Изворниот текст не е пречистен. Проверете ја применливата верзија пред да донесете заклучок.",
    "Material norm text differs for a highly similar proposal/existing assertion.": "Текстот на одредбата се разликува од многу слична важечка одредба.",
    "Norm text differs for a highly similar assertion.": "Текстот на одредбата се разликува од многу слична важечка одредба.",
    "Numeric values differ.": "Бројчените вредности се разликуваат.",
    "Different deadlines for the same obligation/procedure.": "Роковите се разликуваат за иста обврска или постапка.",
    "Deadline differs for the same case.": "Рокот се разликува за истиот правен случај.",
    "Competence assigned to different institutions.": "Надлежноста им е доделена на различни институции.",
    "Competence appears to be transferred to a different institution.": "Се чини дека надлежноста е пренесена на друга институција.",
    "Same/similar norm text assigns the rule to a different subject/addressat.": "Истата или слична одредба се однесува на друг субјект или адресат.",
    "Subject/addressat differs for the same or highly similar norm.": "Субјектот или адресатот се разликува кај иста или многу слична одредба.",
    "Existing condition appears removed.": "Се чини дека постојниот услов е отстранет.",
    "Existing exception appears removed.": "Се чини дека постојниот исклучок е отстранет.",
    "Proposal removes an existing condition.": "Предлогот отстранува постоен услов.",
    "Proposal removes an existing exception.": "Предлогот отстранува постоен исклучок.",
    "Different definition content for the same/similar term.": "Дефинициите за ист или сличен поим се разликуваат.",
    "Definition content differs.": "Содржината на дефиницијата се разликува.",
    "Different sanction for same/similar violation.": "Санкциите се разликуваат за иста или слична повреда.",
    "Sanction differs.": "Санкцијата се разликува.",
    "Permission/prohibition contradiction.": "Дозволата и забраната се спротивставени.",
    "Permission and prohibition cannot both govern the same case.": "Дозволата и забраната не можат да важат истовремено за истиот случај.",
    "Obligation/prohibition contradiction.": "Обврската и забраната се спротивставени.",
    "Obligation and prohibition collide for the same case.": "Обврската и забраната се судираат во истиот случај.",
    "Applicability filter found blocking differences.": "Проверката на применливоста утврди суштински разлики меѓу одредбите.",
    "Existing assertion is not valid on as_of_date.": "Референтната одредба не важи на датумот на анализа.",
    "Proposal and existing assertion have identical normalized source text.": "Предлогот и референтната одредба имаат ист нормализиран текст.",
    "No high-precision rule matched.": "Правилата со висока доверба не утврдија судир.",
    "Proposal adds an exception/special case.": "Предлогот додава исклучок или посебен случај.",
    "Proposal appears to add an exception rather than contradict the general rule.": "Се чини дека предлогот додава исклучок од општото правило.",
    "Proposal narrows the case by adding a condition.": "Предлогот го стеснува опфатот со додавање услов.",
    "Proposal appears to regulate a narrower conditioned case.": "Се чини дека предлогот уредува потесен случај со дополнителен услов.",
}


def localize_interface(text: str) -> str:
    return SERBIAN["interface"].get(text, text) if UI_LANGUAGE.get() == "sr" else text


def corpus_status() -> tuple[bool, bool]:
    if not ASSERTION_DB.is_file():
        return False, False
    try:
        uri = f"{ASSERTION_DB.resolve().as_uri()}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            marker = connection.execute(
                "SELECT value FROM meta WHERE key = 'jurisdiction'"
            ).fetchone()
            if marker is None or marker[0] != '"MK"':
                return False, False
            indexed = connection.execute("SELECT 1 FROM corpus_units LIMIT 1").fetchone() is not None
            return indexed, indexed
    except sqlite3.Error:
        return False, False


def normalize_document_type(value: Any) -> str:
    value = str(value or "").strip()
    return value if value in DOCUMENT_TYPES else "proposal"


def normalize_assertion_mode(value: Any) -> str:
    value = str(value or "").strip()
    return value if value in ASSERTION_MODES else "local_article_fallback"


def display_label(value: Any) -> str:
    text = str(value or "")
    labels = SERBIAN["DISPLAY_LABELS"] if UI_LANGUAGE.get() == "sr" else DISPLAY_LABELS
    return labels.get(text, text)


def display_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    labels = SERBIAN["DISPLAY_TEXTS"] if UI_LANGUAGE.get() == "sr" else DISPLAY_TEXTS
    if text in labels:
        return labels[text]
    if text in DISPLAY_LABELS:
        return display_label(text)
    match = re.fullmatch(r"applicability_score_below_([0-9.]+)", text)
    if match:
        prefix = "ocena primenljivosti je ispod praga" if UI_LANGUAGE.get() == "sr" else "оценката на применливост е под прагот"
        return f"{prefix} {match.group(1)}"
    return text


def display_slot_diff(diff: dict[str, Any]) -> dict[str, Any]:
    item = dict(diff)
    item["slot_label"] = display_label(item.get("slot"))
    item["reason"] = display_text(item.get("reason"))
    return item


def truthy_marker(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "da"}


def marker_role_summary(finding: dict[str, Any]) -> tuple[list[str], list[str]]:
    proposal_only: list[str] = []
    existing_only: list[str] = []
    seen_proposal: set[str] = set()
    seen_existing: set[str] = set()
    for sub in finding.get("sub_findings") or []:
        reasons = set(str(item) for item in (sub.get("reasons") or []))
        if sub.get("type") not in {"raw_article_sentence_delta", "raw_article_marker_delta"} and "named_marker_delta" not in reasons:
            continue
        for marker in sub.get("marker_diffs") or []:
            text = str(marker.get("marker") or "").strip()
            if not text:
                continue
            if truthy_marker(marker.get("proposal_has")) and not truthy_marker(marker.get("existing_has")):
                if text not in seen_proposal:
                    proposal_only.append(text)
                    seen_proposal.add(text)
            if truthy_marker(marker.get("existing_has")) and not truthy_marker(marker.get("proposal_has")):
                if text not in seen_existing:
                    existing_only.append(text)
                    seen_existing.add(text)
    return proposal_only, existing_only


def institution_like_marker(value: str) -> bool:
    normalized = value.lower()
    return any(
        token in normalized
        for token in (
            "ministarstvo",
            "sud",
            "tužilaštvo",
            "tuzilastvo",
            "agencija",
            "vlada",
            "skupština",
            "skupstina",
            "registrator",
        )
    )


def display_type_override(rule: dict[str, Any], finding: dict[str, Any]) -> dict[str, Any]:
    conflict_type = str(rule.get("conflict_type") or rule.get("rule_id") or "")
    if conflict_type != "material_norm_text_changed":
        return {}
    proposal_markers, existing_markers = marker_role_summary(finding)
    if not proposal_markers and not existing_markers:
        return {}
    combined = proposal_markers + existing_markers
    display_type = "changed_competent_institution" if any(institution_like_marker(item) for item in combined) else "changed_norm_subject"
    slot_label = "institucija" if display_type == "changed_competent_institution" else "rola/adresat"
    reason = (
        f"Promenjena je {slot_label} norme: u predlogu "
        f"{', '.join(proposal_markers) or 'nije jasno navedeno'}, "
        f"a u važećem tekstu {', '.join(existing_markers) or 'nije jasno navedeno'}."
    )
    return {
        "display_type": display_type,
        "reason": reason,
        "slot_diff": {
            "slot": "institution_ids" if display_type == "changed_competent_institution" else "subject",
            "slot_label": "institucije" if display_type == "changed_competent_institution" else "rola/adresat",
            "proposal": ", ".join(proposal_markers),
            "existing": ", ".join(existing_markers),
            "reason": reason,
        },
    }


CYR_TO_LAT = str.maketrans(
    {
        "А": "A",
        "Б": "B",
        "В": "V",
        "Г": "G",
        "Д": "D",
        "Ђ": "Đ",
        "Е": "E",
        "Ж": "Ž",
        "З": "Z",
        "И": "I",
        "Ј": "J",
        "К": "K",
        "Л": "L",
        "Љ": "Lj",
        "М": "M",
        "Н": "N",
        "Њ": "Nj",
        "О": "O",
        "П": "P",
        "Р": "R",
        "С": "S",
        "Т": "T",
        "Ћ": "Ć",
        "У": "U",
        "Ф": "F",
        "Х": "H",
        "Ц": "C",
        "Ч": "Č",
        "Џ": "Dž",
        "Ш": "Š",
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "ђ": "đ",
        "е": "e",
        "ж": "ž",
        "з": "z",
        "и": "i",
        "ј": "j",
        "к": "k",
        "л": "l",
        "љ": "lj",
        "м": "m",
        "н": "n",
        "њ": "nj",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "ћ": "ć",
        "у": "u",
        "ф": "f",
        "х": "h",
        "ц": "c",
        "ч": "č",
        "џ": "dž",
        "ш": "š",
    }
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def local_env_values() -> dict[str, str]:
    path = Path(".env")
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def configured_model() -> str:
    env_values = local_env_values()
    return os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or ""


def file_hash_version(path: Path) -> str:
    if not path.exists():
        return "missing"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    return f"{path.name}:{digest}"


def prompt_version() -> str:
    return file_hash_version(PROMPT_FILE)


def analysis_options(
    llm_analysis: bool,
    document_type: str = "proposal",
    assertion_mode: str = "local_article_fallback",
) -> dict[str, Any]:
    return {
        **DEFAULT_ANALYSIS_OPTIONS,
        "llm_analysis": bool(llm_analysis),
        "document_type": normalize_document_type(document_type),
        "assertion_mode": normalize_assertion_mode(assertion_mode),
        "algorithm_version": APP_ALGORITHM_VERSION,
        "prompt_version": prompt_version(),
        "llm_model": configured_model(),
    }


def read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp1250", "cp1251", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def extract_docx(path: Path) -> str:
    return extract_plain_text(path)


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on local optional package
        raise RuntimeError("PDF ekstrakcija zahteva pypdf paket. Pokreni: python -m pip install pypdf") from exc
    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    text = "\n\n".join(page for page in pages if page)
    if not text.strip():
        raise RuntimeError("PDF датотеката нема текст што може да се извлече.")
    return text


def extract_upload_text(filename: str, data: bytes) -> tuple[str, list[str]]:
    RUN_ROOT.mkdir(exist_ok=True)
    suffix = Path(filename or "upload.txt").suffix.lower()
    if suffix == ".doc":
        raise RuntimeError(
            "Stari Word .doc format nije podržan. Otvori fajl u Word/LibreOffice i sačuvaj kao .docx ili .txt."
        )
    if suffix not in {".txt", ".docx", ".pdf"}:
        raise RuntimeError(f"Tip fajla {suffix or '(bez ekstenzije)'} nije podržan. Koristi .txt, .docx ili tekstualni .pdf.")
    temp = RUN_ROOT / f"upload_{uuid.uuid4().hex}{suffix or '.txt'}"
    temp.write_bytes(data)
    warnings: list[str] = []
    try:
        if suffix == ".docx":
            text = extract_docx(temp)
        elif suffix == ".pdf":
            text = extract_pdf(temp)
        else:
            text = read_text_file(temp)
    finally:
        try:
            temp.unlink()
        except OSError:
            pass
    if not text.strip():
        raise RuntimeError("Не е извлечен текст. Користете TXT или DOCX или залепете го текстот.")
    return text, warnings


def latinize(text: str) -> tuple[str, bool]:
    cyr_count = len(re.findall(r"[А-Яа-яЉЊЂЋЏљњђћџ]", text or ""))
    lat_count = len(re.findall(r"[A-Za-zČĆŽŠĐčćžšđ]", text or ""))
    should_latinize = cyr_count > max(20, lat_count * 0.25)
    return (text.translate(CYR_TO_LAT), True) if should_latinize else (text, False)


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[\u200b-\u200f\ufeff]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def article_map(text: str) -> list[dict[str, Any]]:
    matches = list(re.finditer(r"(?im)^\s*(?:Član|Clan)\s+([0-9]+[a-zA-Z]?)\.?", text or ""))
    out = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        out.append(
            {
                "article": match.group(1),
                "start": match.start(),
                "end": end,
                "preview": re.sub(r"\s+", " ", text[match.start() : min(end, match.start() + 260)]).strip(),
            }
        )
    return out


def compact_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def iter_article_sections(text: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"(?im)^\s*(?:Član|Clan)\s+([0-9]+[a-zA-Z]?)\.?", text or ""))
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        article_num = match.group(1)
        article_text = compact_ws(text[match.start() : end])
        if article_text:
            sections.append((article_num, article_text))
    return sections


def document_context_text(text: str, max_chars: int = 2200) -> str:
    match = re.search(r"(?im)^\s*(?:Član|Clan)\s+[0-9]+[a-zA-Z]?\s*\.?", text or "")
    if match:
        preamble = compact_ws(text[: match.start()])
        if preamble:
            return preamble[:max_chars]
    return compact_ws(text)[:max_chars]


def strip_article_heading(article_text: str) -> str:
    return compact_ws(re.sub(r"(?im)^\s*(?:Član|Clan)\s+[0-9]+[a-zA-Z]?\s*\.?", "", article_text or "", count=1))


def infer_article_structure(article_num: str, article_text: str) -> dict[str, Any]:
    body = strip_article_heading(article_text)
    definition_matches = list(
        re.finditer(
            r"(?is)(?:u\s+smislu\s+ovog\s+propisa,\s*)?(?P<subject>[^.;]{2,180}?)\s+(?:označava|oznacava|znači|znaci|jeste|podrazumeva)\s+(?P<object>[^.]+)",
            body,
        )
    )
    if definition_matches:
        definition = definition_matches[-1]
        subject = compact_ws(definition.group("subject"))
        obj = compact_ws(definition.group("object"))
        return {
            "subject": {"text": subject, "normalized": subject},
            "action": {"action_type": "definition", "modality": "definition"},
            "object": {"text": obj, "normalized": obj},
            "norm_polarity": "definition",
            "sanction": {},
        }
    sanction_match = re.search(
        r"(?is)(?P<sanction>(?:novčana|novcana|zatvorska)?\s*kazna[^.;]*|kazniće se[^.;]*|kaznice se[^.;]*|izriče se[^.;]*kazna[^.;]*)",
        body,
    )
    if sanction_match:
        sanction_text = compact_ws(sanction_match.group("sanction"))
        subject = compact_ws(body[: sanction_match.start()] or f"Član {article_num}")
        return {
            "subject": {"text": subject, "normalized": subject},
            "action": {"action_type": "sanction", "modality": "sanction"},
            "object": {"text": body, "normalized": body},
            "norm_polarity": "sanction",
            "sanction": {"exists": True, "text": sanction_text, "type": sanction_text, "amount": sanction_text},
        }
    return {
        "subject": {"text": f"Član {article_num}", "normalized": f"član {article_num}"},
        "action": {"action_type": "obligation", "modality": "unspecified"},
        "object": {"text": article_text, "normalized": article_text},
        "norm_polarity": "obligation",
        "sanction": {},
    }


def write_local_proposal_assertions(path: Path, text: str, analysis_id: str, source_path: Path) -> None:
    doc_id = f"PROPOSAL_{analysis_id}"
    context = document_context_text(text)
    assertions: list[dict[str, Any]] = []
    for article_num, article_text in iter_article_sections(text):
        structured = infer_article_structure(article_num, article_text)
        assertions.append(
            {
                "id": f"{doc_id}_raw_article_{article_num}",
                "doc_id": doc_id,
                "source_path": str(source_path),
                "document_context_text": context,
                "source_text": article_text,
                "article_num": article_num,
                "raw_source_fallback": True,
                "proposal_assertion_origin": "local_article_fallback",
                "subject": structured["subject"],
                "action": structured["action"],
                "object": structured["object"],
                "conditions": [],
                "exceptions": [],
                "scope": {},
                "norm_polarity": structured["norm_polarity"],
                "hierarchy_level": "law",
                "temporal": {},
                "sanction": structured["sanction"],
                "validity": {},
            }
        )
    if not assertions:
        structured = infer_article_structure("1", text)
        assertions.append(
            {
                "id": f"{doc_id}_raw_article_1",
                "doc_id": doc_id,
                "source_path": str(source_path),
                "document_context_text": context,
                "source_text": compact_ws(text),
                "article_num": "1",
                "raw_source_fallback": True,
                "proposal_assertion_origin": "local_article_fallback",
                "subject": structured["subject"],
                "action": structured["action"],
                "object": structured["object"],
                "conditions": [],
                "exceptions": [],
                "scope": {},
                "norm_polarity": structured["norm_polarity"],
                "hierarchy_level": "law",
                "temporal": {},
                "sanction": structured["sanction"],
                "validity": {},
            }
        )
    path.write_text(json.dumps(assertions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preprocess_text(text: str) -> tuple[str, dict[str, Any]]:
    original = text or ""
    cleaned = clean_text(original)
    articles = [
        {"article": number, "start": start, "end": end, "preview": compact_ws(cleaned[start:min(end, start + 260)])}
        for number, start, end, _ in article_sections(cleaned)
    ]
    warnings = []
    if len(cleaned) < 500:
        warnings.append("Текстот е краток за предлог-пропис.")
    if not articles:
        warnings.append("Не се препознаени членови.")
    return cleaned, {
        "transliterated": False,
        "original_length": len(original),
        "cleaned_length": len(cleaned),
        "article_count": len(articles),
        "articles": articles,
        "warnings": warnings,
    }


def db_connect() -> sqlite3.Connection:
    con = sqlite3.connect(APP_DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS analyses (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            filename TEXT NOT NULL DEFAULT '',
            original_text TEXT NOT NULL DEFAULT '',
            cleaned_text TEXT NOT NULL DEFAULT '',
            preprocessing_json TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'draft',
            error TEXT NOT NULL DEFAULT '',
            report_json TEXT NOT NULL DEFAULT '',
            report_md TEXT NOT NULL DEFAULT '',
            run_dir TEXT NOT NULL DEFAULT '',
            algorithm_version TEXT NOT NULL DEFAULT '',
            prompt_version TEXT NOT NULL DEFAULT '',
            llm_model TEXT NOT NULL DEFAULT '',
            llm_enabled INTEGER NOT NULL DEFAULT 0,
            analysis_options_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    columns = {row["name"] for row in con.execute("PRAGMA table_info(analyses)")}
    if "description" not in columns:
        con.execute("ALTER TABLE analyses ADD COLUMN description TEXT NOT NULL DEFAULT ''")
    for column, ddl in {
        "docx_source": "ALTER TABLE analyses ADD COLUMN docx_source BLOB",
        "algorithm_version": "ALTER TABLE analyses ADD COLUMN algorithm_version TEXT NOT NULL DEFAULT ''",
        "prompt_version": "ALTER TABLE analyses ADD COLUMN prompt_version TEXT NOT NULL DEFAULT ''",
        "llm_model": "ALTER TABLE analyses ADD COLUMN llm_model TEXT NOT NULL DEFAULT ''",
        "llm_enabled": "ALTER TABLE analyses ADD COLUMN llm_enabled INTEGER NOT NULL DEFAULT 0",
        "analysis_options_json": "ALTER TABLE analyses ADD COLUMN analysis_options_json TEXT NOT NULL DEFAULT '{}'",
    }.items():
        if column not in columns:
            con.execute(ddl)
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            analysis_id TEXT NOT NULL,
            finding_id TEXT NOT NULL,
            finding_kind TEXT NOT NULL,
            verdict TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            finding_snapshot_json TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(analysis_id, finding_id)
        )
        """
    )
    feedback_columns = {row["name"] for row in con.execute("PRAGMA table_info(feedback)")}
    if "finding_snapshot_json" not in feedback_columns:
        con.execute("ALTER TABLE feedback ADD COLUMN finding_snapshot_json TEXT NOT NULL DEFAULT ''")
    backfill_analysis_versions(con)
    con.commit()
    return con


def report_has_llm_results(report: dict[str, Any]) -> bool:
    for case in report.get("cases") or []:
        for finding in case.get("findings") or []:
            if finding.get("verifier_result"):
                return True
    return False


def read_analysis_report_for_backfill(row: sqlite3.Row) -> dict[str, Any] | None:
    if row["report_json"]:
        try:
            return json.loads(row["report_json"])
        except json.JSONDecodeError:
            return None
    report_path = Path(row["run_dir"] or "") / "conflict_report.json"
    if report_path.exists():
        try:
            return json.loads(report_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
    return None


def backfill_analysis_versions(con: sqlite3.Connection) -> None:
    rows = con.execute(
        """
        SELECT id, report_json, run_dir, algorithm_version, analysis_options_json
        FROM analyses
        WHERE algorithm_version = '' OR analysis_options_json = '' OR analysis_options_json = '{}'
        """
    ).fetchall()
    for row in rows:
        report = read_analysis_report_for_backfill(row)
        report_options = (report or {}).get("ui_options") or {}
        llm_enabled = bool(report_options.get("llm_analysis")) or bool(report and report_has_llm_results(report))
        version = report_options.get("algorithm_version") or "legacy-before-versioning"
        options = {
            **DEFAULT_ANALYSIS_OPTIONS,
            "llm_analysis": llm_enabled,
            "document_type": normalize_document_type(report_options.get("document_type")),
            "assertion_mode": normalize_assertion_mode(report_options.get("assertion_mode")),
            "algorithm_version": version,
            "prompt_version": report_options.get("prompt_version") or prompt_version(),
            "llm_model": report_options.get("llm_model") or "",
        }
        con.execute(
            """
            UPDATE analyses
            SET algorithm_version = ?, prompt_version = ?, llm_model = ?, llm_enabled = ?,
                analysis_options_json = ?
            WHERE id = ?
            """,
            (
                options["algorithm_version"],
                options["prompt_version"],
                options["llm_model"],
                int(options["llm_analysis"]),
                json.dumps(options, ensure_ascii=False),
                row["id"],
            ),
        )


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def load_analysis(con: sqlite3.Connection, analysis_id: str) -> dict[str, Any]:
    row = con.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not row:
        raise KeyError(analysis_id)
    data = row_to_dict(row)
    docx_source = data.pop("docx_source")
    data["has_docx_source"] = docx_source is not None
    data["preprocessing"] = json.loads(data.pop("preprocessing_json") or "{}")
    data["analysis_options"] = json.loads(data.pop("analysis_options_json") or "{}")
    data["analysis_options"]["document_type"] = normalize_document_type(data["analysis_options"].get("document_type"))
    data["analysis_options"]["assertion_mode"] = normalize_assertion_mode(data["analysis_options"].get("assertion_mode"))
    data["report"] = json.loads(data["report_json"]) if data.get("report_json") else None
    if not data["report"]:
        report_path = Path(data.get("run_dir") or "") / "conflict_report.json"
        if report_path.exists():
            data["report"] = json.loads(report_path.read_text(encoding="utf-8"))
    data["preprocessing"]["warnings"] = [localize_interface(warning) for warning in data["preprocessing"].get("warnings", [])]
    if data["report"]:
        data["report"]["ui_normalized"] = normalize_report(data["report"])
    data["feedback"] = {
        item["finding_id"]: row_to_dict(item)
        for item in con.execute("SELECT * FROM feedback WHERE analysis_id = ?", (analysis_id,))
    }
    return data


def word_findings(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    normalized = (analysis.get("report") or {}).get("ui_normalized") or {}
    return [finding for key in ("conflicts", "candidates", "formal") for finding in normalized.get(key, [])]


def export_review_docx(analysis_id: str) -> tuple[str, bytes]:
    with db_connect() as con:
        con.execute("BEGIN")
        row = con.execute("SELECT docx_source FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        if row is None:
            raise KeyError(analysis_id)
        analysis = load_analysis(con, analysis_id)
    source = row["docx_source"]
    if not source or analysis["status"] != "done":
        raise ValueError("Отворете го изворниот DOCX и завршете ја анализата пред зачувување.")
    if analysis["original_text"].strip() != extract_plain_text(BytesIO(source)).strip():
        raise ValueError("Текстот во уредувачот се разликува од изворниот DOCX. Отворете го DOCX и внесете ги измените во наодите.")
    filename = Path(analysis["filename"]).stem or "Предлог"
    data = reviewed_docx(source, word_findings(analysis), analysis["feedback"], UI_LANGUAGE.get())
    return f"{filename}_review.docx", data


def current_finding_snapshot(con: sqlite3.Connection, analysis_id: str, finding_id: str) -> str:
    row = con.execute("SELECT report_json, run_dir FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not row:
        return ""
    report = json.loads(row["report_json"]) if row["report_json"] else None
    if not report:
        report_path = Path(row["run_dir"] or "") / "conflict_report.json"
        if report_path.exists():
            report = json.loads(report_path.read_text(encoding="utf-8"))
    if not report:
        return ""
    normalized = normalize_report(report)
    for bucket in ("conflicts", "candidates", "formal"):
        for item in normalized.get(bucket) or []:
            if item.get("id") == finding_id:
                snapshot = dict(item)
                snapshot["ui_bucket"] = bucket
                return json.dumps(snapshot, ensure_ascii=False)
    return ""


def load_json_object(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        loaded = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def verdict_rate(counter: Counter[str]) -> dict[str, Any]:
    confirmed = counter.get("confirmed", 0)
    false_positive = counter.get("false_positive", 0)
    uncertain = counter.get("uncertain", 0)
    decided = confirmed + false_positive
    return {
        "confirmed": confirmed,
        "false_positive": false_positive,
        "uncertain": uncertain,
        "decided": decided,
        "total": sum(counter.values()),
        "positive_rate_percent": round(confirmed * 100.0 / decided, 2) if decided else None,
    }


def pair_model_score_range(score: Any) -> str:
    try:
        value = float(score)
    except (TypeError, ValueError):
        return "missing"
    if value < 0.4763613131:
        return "<0.476"
    if value < 0.5199362785:
        return "0.476-0.520"
    if value < 0.70:
        return "0.520-0.700"
    if value < 0.85:
        return "0.700-0.850"
    if value < 0.90:
        return "0.850-0.900"
    if value < 0.95:
        return "0.900-0.950"
    return ">=0.950"


def has_pair_model_data(pair_model: Any) -> bool:
    if not isinstance(pair_model, dict) or not pair_model:
        return False
    return any(
        pair_model.get(key) not in (None, "", {}, [])
        for key in ("score", "stack_score", "tfidf_score", "bert_score", "bucket", "model_name", "error")
    )


def pair_model_bucket(snapshot: dict[str, Any]) -> str:
    pair_model = snapshot.get("pair_model_assessment") if isinstance(snapshot, dict) else {}
    if not has_pair_model_data(pair_model):
        return "missing"
    if pair_model.get("error"):
        return "error"
    return str(pair_model.get("bucket") or "unknown")


def policy_recommendation(stats: dict[str, Any]) -> str:
    decided = int(stats.get("decided") or 0)
    positive_rate = stats.get("positive_rate_percent")
    false_positive = int(stats.get("false_positive") or 0)
    if decided < 5:
        return "needs_more_feedback"
    if positive_rate is not None and positive_rate >= 95.0 and false_positive == 0:
        return "candidate_for_auto_red_review"
    if positive_rate is not None and positive_rate >= 85.0:
        return "candidate_for_stronger_rule"
    if false_positive:
        return "keep_yellow_or_tighten"
    return "review_manually"


def feedback_dashboard_payload(con: sqlite3.Connection) -> dict[str, Any]:
    rows = [
        row_to_dict(row)
        for row in con.execute(
            """
            SELECT f.*, a.title AS analysis_title, a.algorithm_version, a.llm_enabled
            FROM feedback f
            LEFT JOIN analyses a ON a.id = f.analysis_id
            ORDER BY f.updated_at
            """
        )
    ]
    analyses_total = con.execute("SELECT COUNT(*) AS count FROM analyses").fetchone()["count"]
    by_verdict: Counter[str] = Counter()
    by_bucket: dict[str, Counter[str]] = defaultdict(Counter)
    by_rule: dict[str, Counter[str]] = defaultdict(Counter)
    by_type: dict[str, Counter[str]] = defaultdict(Counter)
    by_pair_model_bucket: dict[str, Counter[str]] = defaultdict(Counter)
    by_pair_model_score_range: dict[str, Counter[str]] = defaultdict(Counter)
    candidate_groups: dict[str, Counter[str]] = defaultdict(Counter)
    candidate_examples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    red_fp_groups: dict[str, Counter[str]] = defaultdict(Counter)
    pair_model_examples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    snapshot_count = 0
    pair_model_snapshot_count = 0

    for row in rows:
        verdict = str(row.get("verdict") or "")
        by_verdict[verdict] += 1
        snapshot = load_json_object(row.get("finding_snapshot_json"))
        if snapshot:
            snapshot_count += 1
        bucket = str(snapshot.get("ui_bucket") or row.get("finding_kind") or "unknown")
        rule_id = str(snapshot.get("rule_id") or "")
        finding_type = str(snapshot.get("type") or snapshot.get("category") or "")
        key = rule_id or finding_type or "(missing)"
        by_bucket[bucket][verdict] += 1
        if rule_id:
            by_rule[rule_id][verdict] += 1
        if finding_type:
            by_type[finding_type][verdict] += 1
        substantive = (snapshot.get("kind") == "substantive") or bool(snapshot.get("pair_model_assessment"))
        if substantive:
            pair_model = snapshot.get("pair_model_assessment") if isinstance(snapshot.get("pair_model_assessment"), dict) else {}
            pm_bucket = pair_model_bucket(snapshot)
            pm_score = pair_model.get("score") if isinstance(pair_model, dict) else None
            pm_range = pair_model_score_range(pm_score)
            by_pair_model_bucket[pm_bucket][verdict] += 1
            by_pair_model_score_range[pm_range][verdict] += 1
            if has_pair_model_data(pair_model):
                pair_model_snapshot_count += 1
            if len(pair_model_examples[pm_range]) < 5:
                pair_model_examples[pm_range].append(
                    {
                        "analysis_id": row.get("analysis_id") or "",
                        "finding_id": row.get("finding_id") or "",
                        "analysis_title": row.get("analysis_title") or "",
                        "type": finding_type,
                        "rule_id": rule_id,
                        "bucket": pm_bucket,
                        "score": pm_score,
                        "verdict": verdict,
                        "proposal_article": snapshot.get("proposal_article") or "",
                        "existing_doc_id": snapshot.get("existing_doc_id") or "",
                        "existing_article": snapshot.get("existing_article") or "",
                    }
                )
        if bucket == "candidates":
            candidate_groups[key][verdict] += 1
            if len(candidate_examples[key]) < 5:
                candidate_examples[key].append(
                    {
                        "analysis_id": row.get("analysis_id") or "",
                        "finding_id": row.get("finding_id") or "",
                        "analysis_title": row.get("analysis_title") or "",
                        "type": finding_type,
                        "rule_id": rule_id,
                        "verdict": verdict,
                        "proposal_article": snapshot.get("proposal_article") or "",
                        "existing_doc_id": snapshot.get("existing_doc_id") or "",
                        "existing_article": snapshot.get("existing_article") or "",
                        "note": row.get("note") or "",
                    }
                )
        if bucket == "conflicts" and verdict == "false_positive":
            red_fp_groups[key][verdict] += 1

    candidate_policy = []
    for key, counter in candidate_groups.items():
        stats = verdict_rate(counter)
        candidate_policy.append(
            {
                "rule_or_type": key,
                **stats,
                "recommendation": policy_recommendation(stats),
                "examples": candidate_examples.get(key, []),
            }
        )
    candidate_policy.sort(
        key=lambda item: (
            item["recommendation"] != "candidate_for_auto_red_review",
            -(item.get("positive_rate_percent") or 0),
            -item["confirmed"],
            item["rule_or_type"],
        )
    )
    pair_model_policy = []
    for key, counter in by_pair_model_score_range.items():
        if key == "missing":
            continue
        stats = verdict_rate(counter)
        pair_model_policy.append(
            {
                "score_range": key,
                **stats,
                "recommendation": policy_recommendation(stats),
                "examples": pair_model_examples.get(key, []),
            }
        )
    pair_model_policy.sort(
        key=lambda item: (
            item["score_range"] == "missing",
            item["score_range"],
        )
    )

    return {
        "summary": {
            "analyses_total": analyses_total,
            "feedback_total": len(rows),
            "feedback_with_snapshot": snapshot_count,
            "feedback_with_pair_model": pair_model_snapshot_count,
            "verdicts": dict(by_verdict),
            "overall": verdict_rate(by_verdict),
            "by_bucket": {bucket: verdict_rate(counter) for bucket, counter in sorted(by_bucket.items())},
            "by_pair_model_bucket": {bucket: verdict_rate(counter) for bucket, counter in sorted(by_pair_model_bucket.items())},
            "by_pair_model_score_range": {bucket: verdict_rate(counter) for bucket, counter in sorted(by_pair_model_score_range.items())},
        },
        "by_rule": {key: verdict_rate(counter) for key, counter in sorted(by_rule.items())},
        "by_type": {key: verdict_rate(counter) for key, counter in sorted(by_type.items())},
        "candidate_policy": candidate_policy,
        "pair_model_policy": pair_model_policy,
        "red_false_positive_groups": {
            key: verdict_rate(counter) for key, counter in sorted(red_fp_groups.items())
        },
    }


def create_analysis(
    title: str,
    description: str,
    filename: str,
    original_text: str,
    document_type: str = "proposal",
    assertion_mode: str = "local_article_fallback",
    upload_warnings: list[str] | None = None,
    docx_source: bytes | None = None,
    source_id: str = "",
) -> dict[str, Any]:
    cleaned, prep = preprocess_text(original_text)
    prep["warnings"] = list(prep.get("warnings") or []) + list(upload_warnings or [])
    analysis_id = uuid.uuid4().hex[:12]
    now = utc_now()
    options = analysis_options(False, document_type, assertion_mode)
    with db_connect() as con:
        if docx_source is None and source_id:
            row = con.execute("SELECT docx_source FROM analyses WHERE id = ?", (source_id,)).fetchone()
            if row:
                docx_source = row["docx_source"]
        con.execute(
            """
            INSERT INTO analyses (
                id, title, description, filename, original_text, cleaned_text, preprocessing_json,
                status, run_dir, algorithm_version, prompt_version, llm_model, llm_enabled,
                analysis_options_json, created_at, updated_at, docx_source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_id,
                title or filename or f"Analiza {analysis_id}",
                description or "",
                filename or "",
                original_text or "",
                cleaned,
                json.dumps(prep, ensure_ascii=False),
                "prepared",
                str(RUN_ROOT / analysis_id),
                options["algorithm_version"],
                options["prompt_version"],
                options["llm_model"],
                int(options["llm_analysis"]),
                json.dumps(options, ensure_ascii=False),
                now,
                now,
                docx_source,
            ),
        )
        return load_analysis(con, analysis_id)


def update_analysis_text(
    analysis_id: str,
    text: str,
    title: str = "",
    description: str = "",
    document_type: str = "proposal",
    assertion_mode: str = "local_article_fallback",
) -> dict[str, Any]:
    cleaned, prep = preprocess_text(text)
    now = utc_now()
    options = analysis_options(False, document_type, assertion_mode)
    with db_connect() as con:
        con.execute(
            """
            UPDATE analyses
            SET title = COALESCE(NULLIF(?, ''), title),
                description = ?,
                original_text = ?, cleaned_text = ?, preprocessing_json = ?,
                status = 'prepared', error = '', report_json = '', report_md = '',
                algorithm_version = ?, prompt_version = ?, llm_model = ?, llm_enabled = ?,
                analysis_options_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                title,
                description,
                text,
                cleaned,
                json.dumps(prep, ensure_ascii=False),
                options["algorithm_version"],
                options["prompt_version"],
                options["llm_model"],
                int(options["llm_analysis"]),
                json.dumps(options, ensure_ascii=False),
                now,
                analysis_id,
            ),
        )
        if con.total_changes == 0:
            raise KeyError(analysis_id)
        return load_analysis(con, analysis_id)


def normalize_report(report: dict[str, Any]) -> dict[str, Any]:
    conflicts_raw: list[dict[str, Any]] = []
    candidates_raw: list[dict[str, Any]] = []
    for case in report.get("cases") or []:
        for finding in case.get("findings") or []:
            status = finding.get("final_status") or ""
            if status == "no_final_conflict":
                continue
            if status not in {"conflict", "needs_verifier", "uncertain", "verifier_error"}:
                continue
            rule = finding.get("rule_result") or {}
            src = finding.get("existing_source") or {}
            evidence = finding.get("evidence") or {}
            retrieval = finding.get("retrieval") or {}
            verifier = finding.get("verifier_result") or {}
            pair_model = finding.get("pair_model_assessment") or {}
            proposal_article = (finding.get("proposal") or case.get("proposal") or {}).get("article_num") or ""
            proposal_assertion_id = str(case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "")
            if not proposal_article and "_raw_article_" in proposal_assertion_id:
                proposal_article = proposal_assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
            if not proposal_article:
                article_match = re.search(r"_([0-9]+[A-Za-z]?)_\d+(?:_|$)", proposal_assertion_id)
                if article_match:
                    proposal_article = article_match.group(1)
            raw_type = rule.get("conflict_type") or rule.get("rule_id") or ""
            display_override = display_type_override(rule, finding)
            display_type = display_override.get("display_type") or raw_type
            display_reason = display_override.get("reason") or display_text(rule.get("reason") or finding.get("final_reason") or "")
            slot_diffs = [display_slot_diff(diff) for diff in (rule.get("slot_diffs") or [])]
            if display_override.get("slot_diff"):
                slot_diffs.insert(0, display_override["slot_diff"])
            item = {
                "id": f"{status.upper()}_{len(conflicts_raw) + len(candidates_raw) + 1:04d}",
                "kind": "substantive",
                "status": status,
                "status_label": display_label(status),
                "severity": "red" if status == "conflict" else "yellow",
                "proposal_assertion_id": proposal_assertion_id,
                "proposal_article": proposal_article,
                "existing_doc_id": src.get("doc_id") or "",
                "existing_title": src.get("title") or "",
                "official_url": src.get("official_url") or "",
                "corpus_status_label": display_label(src.get("corpus_status") or ""),
                "existing_article": src.get("article_num") or "",
                "type": raw_type,
                "display_type": display_type,
                "type_label": display_label(display_type),
                "rule_id": rule.get("rule_id") or "",
                "reason": display_reason,
                "reason_raw": rule.get("reason") or finding.get("final_reason") or "",
                "auto_reason": display_text(finding.get("auto_reason") or ""),
                "algorithm_assessment": {
                    "final_status": finding.get("final_status") or "",
                    "final_status_label": display_label(finding.get("final_status") or ""),
                    "final_source": finding.get("final_source") or "",
                    "final_source_label": display_label(finding.get("final_source") or ""),
                    "final_reason": display_text(finding.get("final_reason") or ""),
                    "route": (finding.get("route") or {}).get("route") or "",
                    "route_label": display_label((finding.get("route") or {}).get("route") or ""),
                    "auto_accepted": bool(finding.get("auto_accepted")),
                    "auto_reason": display_text(finding.get("auto_reason") or ""),
                    "rule_id": rule.get("rule_id") or "",
                    "confidence": rule.get("confidence"),
                    "conflict_type": rule.get("conflict_type") or "",
                    "conflict_type_label": display_label(display_type),
                },
                "llm_assessment": {
                    "verdict": verifier.get("verdict") or "",
                    "verdict_label": display_label(verifier.get("verdict") or ""),
                    "confidence": verifier.get("confidence"),
                    "conflict_type": verifier.get("conflict_type") or "",
                    "conflict_type_label": display_label(verifier.get("conflict_type") or ""),
                    "explanation": display_text(verifier.get("explanation") or ""),
                    "blocking_reason_if_no_conflict": display_text(verifier.get("blocking_reason_if_no_conflict") or ""),
                    "cache_file": finding.get("verifier_cache_file") or "",
                },
                "pair_model_assessment": {
                    "score": pair_model.get("score"),
                    "score_kind": pair_model.get("score_kind") or "",
                    "tfidf_score": pair_model.get("tfidf_score"),
                    "bert_score": pair_model.get("bert_score"),
                    "stack_score": pair_model.get("stack_score"),
                    "stack_mode": pair_model.get("stack_mode") or "",
                    "stack_strategy": pair_model.get("stack_strategy") or "",
                    "stack_weight_bert": pair_model.get("stack_weight_bert"),
                    "bucket": pair_model.get("bucket") or "",
                    "model_name": pair_model.get("model_name") or "",
                    "thresholds": pair_model.get("thresholds") or {},
                    "tfidf_model_name": pair_model.get("tfidf_model_name") or "",
                    "bert_model_dir": pair_model.get("bert_model_dir") or "",
                    "device": pair_model.get("device") or "",
                    "pre_pair_model_status": pair_model.get("pre_pair_model_status") or "",
                    "pre_pair_model_source": pair_model.get("pre_pair_model_source") or "",
                    "pre_pair_model_reason": pair_model.get("pre_pair_model_reason") or "",
                    "error": pair_model.get("error") or "",
                },
                "proposal_quote": evidence.get("proposal_quote") or "",
                "existing_quote": evidence.get("existing_quote") or "",
                "source_path": src.get("source_path") or "",
                "slot_diffs": slot_diffs,
                "sub_findings": finding.get("sub_findings") or [],
                "rank": finding.get("rank"),
                "source_similarity": retrieval.get("source_similarity_score"),
                "score": retrieval.get("score"),
                "doc_prior_score": retrieval.get("doc_prior_score"),
            }
            if is_strong_display_candidate(item):
                item["status"] = "strong_candidate"
                item["severity"] = "red"
                item["reason"] = item["reason"] or "Jak kandidat za konflikt; potvrditi kroz feedback."
            (conflicts_raw if item["severity"] == "red" else candidates_raw).append(item)
    formal = []
    for index, finding in enumerate((report.get("formal_review") or {}).get("findings") or [], start=1):
        formal.append(
            {
                "id": finding.get("id") or f"FORMAL_{index:04d}",
                "kind": "formal",
                "status": finding.get("status") or "needs_review",
                "status_label": display_label(finding.get("status") or "needs_review"),
                "severity": "yellow",
                "proposal_article": finding.get("proposal_article") or "",
                "existing_doc_id": finding.get("existing_doc_id") or "",
                "existing_article": finding.get("existing_article") or "",
                "type": finding.get("type") or "",
                "type_label": display_label(finding.get("type") or ""),
                "rule_id": finding.get("methodology_article") or "",
                "reason": display_text(finding.get("reason") or finding.get("type")),
                "detail": finding.get("detail") or "",
                "proposal_quote": finding.get("proposal_quote") or "",
                "existing_quote": finding.get("existing_quote") or finding.get("date_iso") or "",
                "slot_diffs": [],
            }
        )
    return {
        "summary": report.get("summary") or {},
        "timing": report.get("timing") or {},
        "conflicts": canonicalize_substantive_items(conflicts_raw),
        "candidates": canonicalize_substantive_items(candidates_raw),
        "formal": formal,
    }


def normalized_finding_text(value: str, article: str = "") -> str:
    text = re.sub(r"\s+", " ", value or "").strip().lower()
    if article:
        text = re.sub(rf"^član\s+{re.escape(article)}\.\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(rf"^clan\s+{re.escape(article)}\.\s*", "", text, flags=re.IGNORECASE)
    return text[:220]


def is_strong_display_candidate(item: dict[str, Any]) -> bool:
    if item.get("status") != "needs_verifier":
        return False
    doc_prior = float(item.get("doc_prior_score") or 0.0)
    source_sim = float(item.get("source_similarity") or 0.0)
    rank = int(item.get("rank") or 999)
    if doc_prior < 8.0 or rank > 1:
        return False
    if item.get("rule_id") == "MATERIAL_TEXT_CHANGED_001" and source_sim >= 0.90:
        return True
    if item.get("rule_id") in {"NORM_SUBJECT_CHANGED_001", "COMPETENCE_TRANSFER_001"} and source_sim >= 0.82:
        return True
    if item.get("rule_id") == "DEADLINE_CONFLICT_001" and source_sim >= 0.70:
        return True
    return False


def canonicalize_substantive_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for item in items:
        key = (
            str(item.get("proposal_article") or ""),
            str(item.get("display_type") or item.get("type") or item.get("rule_id") or ""),
            normalized_finding_text(str(item.get("proposal_quote") or ""), str(item.get("proposal_article") or "")),
        )
        groups.setdefault(key, []).append(item)
    out = []
    for values in groups.values():
        ordered = sorted(
            values,
            key=lambda item: (
                0 if item.get("status") == "conflict" else 1,
                -float(item.get("doc_prior_score") or 0.0),
                int(item.get("rank") or 999),
                -float(item.get("score") or 0.0),
            ),
        )
        primary = dict(ordered[0])
        alternatives = [
            {
                "existing_doc_id": item.get("existing_doc_id") or "",
                "existing_article": item.get("existing_article") or "",
                "rank": item.get("rank"),
                "source_similarity": item.get("source_similarity"),
                "status": item.get("status") or "",
            }
            for item in ordered[1:]
        ]
        primary["alternative_count"] = len(alternatives)
        primary["alternatives"] = alternatives
        out.append(primary)
    return sorted(
        out,
        key=lambda item: (
            str(item.get("proposal_article") or "9999"),
            0 if item.get("severity") == "red" else 1,
            int(item.get("rank") or 999),
        ),
    )


def pair_stack_service_health(timeout: float = 1.0) -> dict[str, Any] | None:
    parsed = urlparse(PAIR_STACK_SERVICE_URL.rstrip("/") + "/health")
    if parsed.scheme != "http" or not parsed.hostname:
        return None
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
    try:
        connection.request("GET", parsed.path or "/health", headers={"Accept": "application/json"})
        response = connection.getresponse()
        if response.status >= 400:
            return None
        payload = json.loads(response.read().decode("utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    finally:
        connection.close()
    return payload if isinstance(payload, dict) and payload.get("loaded") else None


def ensure_pair_stack_service() -> str:
    global PAIR_STACK_SERVICE_PROC
    if pair_stack_service_health(timeout=0.75):
        return PAIR_STACK_SERVICE_URL

    if PAIR_STACK_SERVICE_PROC is None or PAIR_STACK_SERVICE_PROC.poll() is not None:
        RUN_ROOT.mkdir(parents=True, exist_ok=True)
        log_path = RUN_ROOT / "pair_stack_service.log"
        log_file = log_path.open("a", encoding="utf-8")
        try:
            PAIR_STACK_SERVICE_PROC = subprocess.Popen(
                [
                    sys.executable,
                    str(Path(__file__).with_name("pair_stack_service.py")),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    PAIR_STACK_SERVICE_URL.rsplit(":", 1)[-1].split("/", 1)[0],
                    "--pair-stack-mode",
                    "f1",
                ],
                cwd=Path(__file__).parent,
                stdout=log_file,
                stderr=log_file,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        finally:
            log_file.close()

    deadline = time.perf_counter() + 90.0
    while time.perf_counter() < deadline:
        health = pair_stack_service_health(timeout=1.0)
        if health:
            return PAIR_STACK_SERVICE_URL
        if PAIR_STACK_SERVICE_PROC and PAIR_STACK_SERVICE_PROC.poll() is not None:
            raise RuntimeError(f"Pair stack service stopped during startup. See {RUN_ROOT / 'pair_stack_service.log'}")
        time.sleep(0.5)
    raise RuntimeError(f"Pair stack service did not become ready. See {RUN_ROOT / 'pair_stack_service.log'}")


def stop_pair_stack_service() -> None:
    global PAIR_STACK_SERVICE_PROC
    if PAIR_STACK_SERVICE_PROC and PAIR_STACK_SERVICE_PROC.poll() is None:
        PAIR_STACK_SERVICE_PROC.terminate()
    PAIR_STACK_SERVICE_PROC = None


atexit.register(stop_pair_stack_service)


def analysis_command(
    proposal_txt: Path,
    run_dir: Path,
    out_json: Path,
    out_md: Path,
    *,
    proposal_json: Path | None = None,
    verifier_json: Path | None = None,
    generate: bool = False,
    document_type: str = "proposal",
    assertion_mode: str = "local_article_fallback",
    pair_stack_service_url: str = "",
) -> list[str]:
    cmd = [
        sys.executable,
        str(Path(__file__).with_name("run_single_proposal_test.py")),
        "--proposal-txt",
        str(proposal_txt),
        "--db",
        str(ASSERTION_DB),
        "--out-dir",
        str(run_dir),
        "--out-json",
        str(out_json),
        "--out-md",
        str(out_md),
        "--timing-detail",
        "phase",
        "--max-rule-rank",
        "8",
        "--char-similarity-limit",
        "10",
        "--document-type",
        normalize_document_type(document_type),
        "--proposal-assertion-origin",
        "api" if normalize_assertion_mode(assertion_mode) == "api_assertions" else "local",
        "--no-api-generated-auto-final",
        "--pair-stack",
        "--pair-stack-mode",
        "f1",
    ]
    if pair_stack_service_url:
        cmd.extend(["--pair-stack-service-url", pair_stack_service_url])
    if proposal_json:
        cmd.extend(["--proposal-json", str(proposal_json)])
    if generate:
        cmd.extend(["--generate", "--overwrite-assertions"])
    if verifier_json:
        cmd.extend(["--verifier-json", str(verifier_json)])
    return cmd


def run_analysis(
    analysis_id: str, document_type: str | None = None, *, use_openai: bool = False,
    extract_norms: bool = False,
) -> dict[str, Any]:
    with db_connect() as con:
        updated = con.execute(
            """
            UPDATE analyses SET status = 'running', error = '', updated_at = ?
            WHERE id = ? AND status NOT IN ('running', 'running_llm')
            """,
            (utc_now(), analysis_id),
        )
        if not updated.rowcount:
            return load_analysis(con, analysis_id)
        analysis = load_analysis(con, analysis_id)
    options = analysis_options(use_openai, document_type or analysis["analysis_options"]["document_type"])
    options.update(pair_model="disabled", prompt_version="", llm_model="")

    started = time.perf_counter()
    try:
        # Use the original input for analyses saved before Cyrillic preservation was enabled.
        proposal = clean_text(analysis["original_text"] or analysis["cleaned_text"])
        run_dir = RUN_ROOT / analysis_id
        run_dir.mkdir(parents=True, exist_ok=True)
        progress_path = run_dir / "verifier_progress.log"
        progress_path.unlink(missing_ok=True)
        if use_openai:
            def progress(current: int, total: int) -> None:
                progress_path.write_text(f"Verifying {current}/{total} articles\n", encoding="utf-8")
                if current == 1:
                    with db_connect() as con:
                        con.execute("UPDATE analyses SET status = 'running_llm' WHERE id = ?", (analysis_id,))

            report = analyze_with_openai(
                ASSERTION_DB, proposal, language=UI_LANGUAGE.get(), progress=progress, extract_norms=extract_norms,
            )
            review = report["llm_review"]
            options.update(llm_model=review["model"], prompt_version=review["prompt_version"])
        else:
            report = analyze_conflicts(ASSERTION_DB, proposal)
        options["algorithm_version"] = report["algorithm"]
        report["ui_options"] = options
        report["timing"] = {"elapsed_seconds": round(time.perf_counter() - started, 2)}
        payload = json.dumps(report, ensure_ascii=False, indent=2)
        (run_dir / "proposal.txt").write_text(proposal, encoding="utf-8")
        (run_dir / "proposal.assertions.json").write_text(
            json.dumps(report["proposal_assertions"], ensure_ascii=False, indent=2), encoding="utf-8"
        )
        report_temp = run_dir / "conflict_report.json.tmp"
        report_temp.write_text(payload, encoding="utf-8")
        report_temp.replace(run_dir / "conflict_report.json")
        with db_connect() as con:
            con.execute(
                """
                UPDATE analyses
                SET status = 'done', error = '', report_json = ?, report_md = '',
                    algorithm_version = ?, prompt_version = ?, llm_model = ?, llm_enabled = ?,
                    analysis_options_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (payload, report["algorithm"], options["prompt_version"], options["llm_model"], int(use_openai),
                 json.dumps(options, ensure_ascii=False), utc_now(), analysis_id),
            )
            return load_analysis(con, analysis_id)
    except Exception:
        with db_connect() as con:
            con.execute(
                "UPDATE analyses SET status = 'error', error = ?, updated_at = ? WHERE id = ?",
                ("Анализата не успеа.", utc_now(), analysis_id),
            )
        raise


def save_feedback(analysis_id: str, finding_id: str, kind: str, verdict: str, note: str) -> dict[str, Any]:
    now = utc_now()
    with db_connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM analyses WHERE id = ?", (analysis_id,)).fetchone():
            raise KeyError(analysis_id)
        if verdict not in {"confirmed", "false_positive", "uncertain"}:
            raise ValueError("Изберете оценка за наодот.")
        feedback_id = uuid.uuid4().hex
        snapshot_json = current_finding_snapshot(con, analysis_id, finding_id)
        con.execute(
            """
            INSERT INTO feedback (
                id, analysis_id, finding_id, finding_kind, verdict, note,
                finding_snapshot_json, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(analysis_id, finding_id) DO UPDATE SET
                finding_kind = excluded.finding_kind,
                verdict = excluded.verdict,
                note = excluded.note,
                finding_snapshot_json = COALESCE(NULLIF(excluded.finding_snapshot_json, ''), feedback.finding_snapshot_json),
                updated_at = excluded.updated_at
            """,
            (feedback_id, analysis_id, finding_id, kind, verdict, note, snapshot_json, now, now),
        )
        return load_analysis(con, analysis_id)


def json_response(handler: BaseHTTPRequestHandler, data: Any, status: int = 200) -> None:
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def text_response(handler: BaseHTTPRequestHandler, text: str, content_type: str = "text/html; charset=utf-8", status: int = 200) -> None:
    payload = text.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length") or "0")
    if not length:
        return {}
    return json.loads(handler.rfile.read(length).decode("utf-8"))


def read_create_payload(handler: BaseHTTPRequestHandler) -> tuple[str, str, str, str, str, str, list[str], bytes | None, str]:
    ctype = handler.headers.get("Content-Type", "")
    if ctype.startswith("multipart/form-data"):
        length = int(handler.headers.get("Content-Length") or "0")
        body = handler.rfile.read(length)
        raw_message = b"Content-Type: " + ctype.encode("utf-8") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
        message = BytesParser(policy=policy.default).parsebytes(raw_message)
        fields: dict[str, str] = {}
        files: dict[str, tuple[str, bytes]] = {}
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition") or ""
            if not name:
                continue
            filename = part.get_filename()
            data = part.get_payload(decode=True) or b""
            if filename:
                files[name] = (Path(filename).name, data)
            else:
                charset = part.get_content_charset() or "utf-8"
                fields[name] = data.decode(charset, errors="replace")
        title = fields.get("title", "")
        description = fields.get("description", "")
        document_type = normalize_document_type(fields.get("document_type"))
        assertion_mode = normalize_assertion_mode(fields.get("assertion_mode"))
        text = fields.get("text", "")
        filename = ""
        warnings: list[str] = []
        source = None
        if "file" in files:
            filename, data = files["file"]
            text, warnings = extract_upload_text(filename, data)
            if Path(filename).suffix.lower() == ".docx":
                source = data
        return title, description, filename, text, document_type, assertion_mode, warnings, source, ""
    payload = read_json_body(handler)
    return (
        str(payload.get("title") or ""),
        str(payload.get("description") or ""),
        str(payload.get("filename") or ""),
        str(payload.get("text") or ""),
        normalize_document_type(payload.get("document_type")),
        normalize_assertion_mode(payload.get("assertion_mode")),
        [],
        None,
        str(payload.get("source_id") or ""),
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "AssertionGenUI/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[ui] {self.address_string()} {fmt % args}", flush=True)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        UI_LANGUAGE.set("sr" if parse_qs(parsed.query).get("lang") == ["sr"] else "mk")
        try:
            if parsed.path in {"/", "/settings"}:
                text_response(self, render_html(settings=parsed.path == "/settings"))
                return
            if parsed.path == "/api/analyses":
                with db_connect() as con:
                    rows = [
                        row_to_dict(row)
                        for row in con.execute(
                            """
                            SELECT id, title, description, filename, status, error,
                                   algorithm_version, prompt_version, llm_model, llm_enabled,
                                   created_at, updated_at
                            FROM analyses ORDER BY updated_at DESC LIMIT 50
                            """
                        )
                    ]
                json_response(self, {"analyses": rows})
                return
            if parsed.path == "/api/feedback-dashboard":
                with db_connect() as con:
                    json_response(self, feedback_dashboard_payload(con))
                return
            match = re.fullmatch(r"/api/analyses/([0-9a-f]{12})/review.docx", parsed.path)
            if match:
                filename, data = export_review_docx(match.group(1))
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
                self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(filename)}")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            progress_match = re.fullmatch(r"/api/analyses/([0-9a-f]{12})/progress", parsed.path)
            if progress_match:
                analysis_id = progress_match.group(1)
                with db_connect() as con:
                    row = con.execute("SELECT status FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
                if row is None:
                    raise KeyError(analysis_id)
                payload = {"status": row["status"]}
                if row["status"] == "running_llm":
                    progress_path = RUN_ROOT / analysis_id / "verifier_progress.log"
                    if progress_path.is_file():
                        matches = re.findall(r"(?m)^Verifying (\d+)/(\d+) ", progress_path.read_text(encoding="utf-8", errors="replace"))
                        if matches:
                            payload["candidate"], payload["candidate_total"] = map(int, matches[-1])
                json_response(self, payload)
                return
            match = re.match(r"^/api/analyses/([0-9a-f]{12})$", parsed.path)
            if match:
                with db_connect() as con:
                    json_response(self, load_analysis(con, match.group(1)))
                return
            text_response(self, "Not found", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
        except KeyError:
            json_response(self, {"error": localize_interface("Анализата не е пронајдена.")}, HTTPStatus.NOT_FOUND)
        except ValueError as exc:
            json_response(self, {"error": localize_interface(str(exc))}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            json_response(self, {"error": localize_interface(str(exc))}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def export_text_on_desktop(self) -> None:
        port = self.server.server_port
        allowed_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
        if (
            os.name != "nt"
            or self.client_address[0] != "127.0.0.1"
            or self.headers.get("Origin") not in allowed_origins
            or self.headers.get("Sec-Fetch-Site") != "same-origin"
        ):
            json_response(self, {"error": "Desktop save is unavailable."}, HTTPStatus.FORBIDDEN)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 8 * 1024 * 1024:
            json_response(self, {"error": "Invalid export size."}, HTTPStatus.BAD_REQUEST)
            return
        if not DESKTOP_SAVE_LOCK.acquire(blocking=False):
            json_response(self, {"error": "A save dialog is already open."}, HTTPStatus.CONFLICT)
            return
        try:
            payload = read_json_body(self)
            content = payload.get("text")
            if not isinstance(content, str) or not content.strip():
                json_response(self, {"error": "No text to export."}, HTTPStatus.BAD_REQUEST)
                return
            supplied_name = str(payload.get("name") or "proposal.txt").replace("\\", "/")
            name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", supplied_name.rsplit("/", 1)[-1])[:200]
            if not name.lower().endswith(".txt"):
                name += ".txt"
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("desktop_save_txt.py"))],
                input=json.dumps({"text": content, "name": name, "lang": UI_LANGUAGE.get()}),
                capture_output=True,
                encoding="utf-8",
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=600,
                check=True,
            )
            json_response(self, json.loads(result.stdout))
        finally:
            DESKTOP_SAVE_LOCK.release()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        UI_LANGUAGE.set("sr" if parse_qs(parsed.query).get("lang") == ["sr"] else "mk")
        try:
            if parsed.path == "/api/export-txt":
                self.export_text_on_desktop()
                return
            if parsed.path == "/api/analyses":
                title, description, filename, text, document_type, assertion_mode, warnings, source, source_id = read_create_payload(self)
                if not text.strip():
                    json_response(self, {"error": localize_interface("Нема текст за анализа.")}, HTTPStatus.BAD_REQUEST)
                    return
                json_response(
                    self,
                    create_analysis(title, description, filename, text, document_type, assertion_mode, warnings, source, source_id),
                    HTTPStatus.CREATED,
                )
                return
            match = re.match(r"^/api/analyses/([0-9a-f]{12})/analyze$", parsed.path)
            if match:
                indexed, ready = corpus_status()
                if not ready:
                    message = ANALYSIS_PENDING if indexed else CORPUS_PENDING
                    json_response(self, {"error": localize_interface(message)}, HTTPStatus.SERVICE_UNAVAILABLE)
                    return
                payload = read_json_body(self)
                use_openai = payload.get("use_openai") is True
                origin = self.headers.get("Origin")
                if use_openai and origin and origin not in {
                    f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}",
                }:
                    json_response(self, {"error": localize_interface("За LLM проверка е потребно локално барање.")},
                                  HTTPStatus.FORBIDDEN)
                    return
                json_response(
                    self,
                    run_analysis(
                        match.group(1),
                        normalize_document_type(payload.get("document_type")),
                        use_openai=use_openai,
                        extract_norms=use_openai and payload.get("extract_norms") is True,
                    ),
                )
                return
            match = re.match(r"^/api/analyses/([0-9a-f]{12})/text$", parsed.path)
            if match:
                payload = read_json_body(self)
                json_response(
                    self,
                    update_analysis_text(
                        match.group(1),
                        str(payload.get("text") or ""),
                        str(payload.get("title") or ""),
                        str(payload.get("description") or ""),
                        normalize_document_type(payload.get("document_type")),
                        normalize_assertion_mode(payload.get("assertion_mode")),
                    ),
                )
                return
            match = re.match(r"^/api/analyses/([0-9a-f]{12})/feedback$", parsed.path)
            if match:
                payload = read_json_body(self)
                json_response(
                    self,
                    save_feedback(
                        match.group(1),
                        str(payload.get("finding_id") or ""),
                        str(payload.get("kind") or ""),
                        str(payload.get("verdict") or ""),
                        str(payload.get("note") or ""),
                    ),
                )
                return
            text_response(self, "Not found", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
        except KeyError:
            json_response(self, {"error": localize_interface("Анализата не е пронајдена.")}, HTTPStatus.NOT_FOUND)
        except ValueError as exc:
            json_response(self, {"error": localize_interface(str(exc))}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            json_response(self, {"error": localize_interface(str(exc))}, HTTPStatus.INTERNAL_SERVER_ERROR)


HTML = r"""<!doctype html>
<html lang="__UI_LANGUAGE__">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__PAGE_TITLE__ · AssertionGen MK</title>
  <style>
    :root {
      color-scheme:light;
      --navy:#142d4e; --navy-dark:#0b203a; --primary:#234d78;
      --ink:#172839; --muted:#506175; --line:#d4dde6; --outline:#899db1;
      --paper:#fff; --surface:#f3f6f9; --tint:#e8eff6;
      --red:#8d303d; --amber:#75510c; --focus:#2376b1;
      --gutter:clamp(14px,3.3vw,50px); --pane-pad:clamp(14px,1.7vw,23px);
      --frame:1600px;
    }
    *,*::before,*::after {box-sizing:border-box}
    [hidden] {display:none!important}
    body {margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 "Segoe UI",Arial,sans-serif}
    h1,h2,h3,h4,p {margin:0}
    h1 {font-size:clamp(1.7rem,3.3vw,2.45rem);line-height:1.16;letter-spacing:-.032em}
    h2 {font-size:1.28rem;line-height:1.25;letter-spacing:-.015em}
    button,input,textarea,select {font:inherit;color:inherit}
    a {color:var(--primary);text-underline-offset:3px}
    :focus-visible {outline:3px solid var(--focus);outline-offset:3px}
    button,.action-link,.pick-file {
      display:inline-flex;align-items:center;justify-content:center;gap:8px;
      border:1px solid var(--outline);border-radius:6px;background:var(--paper);
      min-height:42px;padding:9px 14px;font-weight:700;cursor:pointer;text-decoration:none;line-height:1.25;
    }
    button:hover,.action-link:hover,.pick-file:hover {background:var(--tint)}
    button:disabled {cursor:default}
    button.primary,.pick-file {color:#fff;background:var(--navy);border-color:var(--navy)}
    button.primary:hover:not(:disabled),.file-control:hover .pick-file {background:var(--primary);border-color:var(--primary)}
    #analyzeBtn:disabled,#saveTextBtn:disabled,.feedback button:disabled {
      background:var(--surface);color:var(--muted);border-color:var(--line);
    }
    .app-header {background:var(--navy);color:#fff;box-shadow:0 2px 8px #142d4e23}
    .header-inner {
      display:flex;align-items:center;justify-content:space-between;gap:18px;max-width:var(--frame);
      min-height:82px;margin:auto;padding:13px var(--gutter);
    }
    .brand {display:flex;align-items:center;gap:12px;font-size:1.2rem;font-weight:750;letter-spacing:.01em}
    .brand-mark {
      display:grid;place-items:center;width:42px;height:42px;
      border:1px solid #ffffff83;border-radius:6px;background:#ffffff15;font-size:.88rem;letter-spacing:.04em;
    }
    .app-header nav {display:flex;align-items:center;flex-wrap:wrap;gap:14px}
    .app-header .action-link {border-color:#ffffff6b;background:transparent;color:#fff}
    .app-header .action-link:hover {background:#ffffff22}
    .app-header :focus-visible {outline-color:#aeceea}
    .language {display:flex;align-items:center;gap:10px;color:#edf4fb;font-size:.85rem}
    .language select {min-height:42px;padding:6px 8px;border:1px solid #ffffff6b;border-radius:6px;background:var(--navy-dark);color:#fff}
    .info-dialog {
      width:min(960px,calc(100% - 26px));max-height:calc(100dvh - 32px);margin:auto;padding:0;
      color:var(--ink);background:var(--paper);border:1px solid var(--outline);border-radius:12px;
      box-shadow:0 22px 70px #0b203a55;
    }
    .info-dialog::backdrop {background:#0b203ab0}
    .info-header {
      position:sticky;top:0;z-index:1;display:flex;align-items:center;justify-content:space-between;gap:12px;
      padding:13px clamp(16px,3vw,30px);border-bottom:1px solid var(--line);background:var(--paper);
    }
    .info-header h2 {color:var(--navy-dark);font-size:clamp(1.25rem,3vw,1.65rem)}
    .info-body {display:grid;gap:22px;padding:20px clamp(16px,3vw,30px) 24px}
    .info-section {display:grid;gap:9px}
    .info-section h3 {color:var(--navy);font-size:1.05rem}
    .info-metrics {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:0}
    .info-metrics div {display:flex;flex-direction:column;gap:2px;padding:9px 12px;background:var(--surface);border:1px solid var(--line);border-radius:7px}
    .info-metrics dt {order:1;color:var(--muted);font-size:.82rem}
    .info-metrics dd {margin:0;color:var(--navy-dark);font-size:1.5rem;font-weight:750;font-variant-numeric:tabular-nums}
    .info-flow-title {margin-top:4px;color:var(--navy);font-size:.9rem}
    .info-flow {display:flex;gap:19px;list-style:none;margin:0;padding:0}
    .info-flow li {
      position:relative;flex:1;min-width:0;display:flex;flex-direction:column;gap:3px;
      padding:8px 10px;border:1px solid var(--line);border-radius:7px;background:var(--surface);
    }
    .info-flow li+li::before {content:"→";position:absolute;left:-16px;top:50%;transform:translateY(-50%);color:var(--primary);font-weight:750}
    .info-flow small {color:var(--muted);font-size:.79rem;line-height:1.35}
    .info-llm {padding:8px 10px;border:1px dashed var(--outline);border-radius:7px;background:var(--tint)}
    .info-conflict-groups {display:grid;gap:6px}
    .info-conflict-group {border:1px solid var(--line);border-radius:7px;background:var(--surface)}
    .info-conflict-group summary {cursor:pointer;padding:9px 12px;color:var(--navy);font-weight:700}
    .info-conflict-group summary:focus-visible {outline-offset:-3px}
    .info-conflict-group[open] summary {border-bottom:1px solid var(--line)}
    .info-group-count {color:var(--muted);font-weight:500}
    .info-conflict-group ul {margin:0;padding:8px 20px 10px 30px;columns:2;column-gap:28px}
    .info-conflict-group li {break-inside:avoid;padding-block:2px}
    .info-author {padding-top:10px;border-top:1px solid var(--line)}
    @media (max-width:690px) {
      .info-metrics {grid-template-columns:repeat(2,minmax(0,1fr))}
      .info-conflict-group ul {columns:1}
      .info-flow {flex-direction:column;gap:17px}
      .info-flow li+li::before {content:"↓";left:50%;top:-18px;transform:translateX(-50%);line-height:1}
    }
    .workspace {max-width:var(--frame);margin:auto;padding:0 var(--gutter) 40px}
    .page-heading {padding:28px 0 25px;text-align:center}
    .page-heading h1 {color:var(--navy-dark)}
    .status {
      display:inline-flex;align-items:center;gap:7px;margin-top:8px;
      color:var(--muted);font-size:.88rem;font-weight:650;
    }
    .status::before {content:"";width:7px;height:7px;flex:0 0 7px;border-radius:50%;background:#6c8198}
    .status.done::before,.status.saved::before {background:var(--primary)}
    .status.error {color:var(--red)}
    .status.error::before {background:var(--red)}
    .status.loading::before,.status.running::before,.status.running_llm::before {background:#946210}
    .workspace-grid {display:grid;grid-template-columns:minmax(305px,5fr) minmax(0,6fr);gap:22px}
    .pane,.settings-card {min-width:0;border:1px solid var(--outline);border-radius:11px;background:var(--paper);overflow:hidden}
    .pane-head {padding:17px var(--pane-pad);border-bottom:1px solid var(--line);background:var(--surface);color:var(--navy-dark)}
    .pane-head h2 {border-inline-start:3px solid var(--primary);padding-inline-start:10px}
    .pane-head p {margin-top:4px;padding-inline-start:13px}
    .muted,.analysis-summary,.prep-meta {color:var(--muted);font-size:.87rem}
    .file-row {display:flex;align-items:center;gap:12px;min-width:0;margin:14px var(--pane-pad) 12px}
    .file-name {min-width:0;overflow-wrap:anywhere;font-size:.8rem;line-height:1.4;color:var(--muted);font-weight:600}
    .file-control {position:relative;flex:none}
    .file-control input {position:absolute;width:100%;height:100%;inset:0;opacity:0;cursor:pointer}
    .file-control:focus-within .pick-file {outline:3px solid var(--focus);outline-offset:3px}
    .pick-file {white-space:nowrap}
    .editor-wrap {padding:0 var(--pane-pad)}
    #editor {
      display:block;width:100%;min-height:290px;height:clamp(290px,45vh,620px);resize:vertical;
      border:1px solid var(--outline);border-radius:7px;background:#fcfdfe;padding:14px;line-height:1.65;
    }
    #editor::placeholder {color:var(--muted)}
    .prep-meta:not(:empty) {margin:6px var(--pane-pad) 0}
    .editor-actions {display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:13px var(--pane-pad)}
    #saveTextBtn {color:var(--navy);border-color:var(--outline)}
    #analyzeBtn {padding-inline:18px}
    .history-panel,.quality {border-top:1px solid var(--line);padding:11px var(--pane-pad);background:var(--surface)}
    summary {cursor:pointer;font-weight:700}
    .history-panel summary {color:var(--navy)}
    .history {display:grid;gap:6px;margin-top:9px;max-height:230px;overflow:auto}
    .history button {display:block;text-align:left;overflow-wrap:anywhere;border-color:var(--line);color:var(--navy)}
    .history button span {display:block}
    .corpus-notice,.stale-notice {
      padding:9px var(--pane-pad);color:var(--amber);background:#fff7e5;
      border-bottom:1px solid #eddab1;font-size:.9rem;
    }
    .analysis-summary {padding:11px var(--pane-pad) 0}
    .tabs {
      display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;
      margin:13px var(--pane-pad) 0;padding-bottom:8px;border-bottom:1px solid var(--line);
    }
    .tab {min-height:42px;padding:7px 6px;gap:6px;font-size:.86rem;color:var(--navy);border-color:var(--line)}
    .tab.active {color:#fff;background:var(--navy);border-color:var(--navy)}
    .tab-count {
      display:inline-grid;place-items:center;min-width:21px;height:21px;padding:0 4px;border-radius:4px;
      background:var(--tint);color:var(--navy);font-size:.76rem;font-variant-numeric:tabular-nums;
    }
    .tab.active .tab-count {background:#fff;color:var(--navy)}
    .results-pane {display:flex;flex-direction:column}
    .results-pane > :not(.results) {flex-shrink:0}
    .results {
      display:grid;gap:9px;align-content:start;flex:1 1 0;min-height:0;
      padding:12px var(--pane-pad);overflow-y:auto;contain:size;grid-auto-rows:max-content;
      overscroll-behavior-y:contain;scrollbar-gutter:stable;
    }
    .results:focus-visible {outline-offset:-4px}
    .finding {width:100%;min-width:0;border:1px solid var(--outline);border-radius:7px;overflow:hidden}
    .finding.red {border-inline-start:3px solid var(--red)}
    .finding.yellow {border-inline-start:3px solid #a67727}
    .finding summary {
      display:grid;grid-template-columns:12px minmax(0,1fr) auto;align-items:center;gap:9px;
      list-style:none;padding:11px 12px;color:var(--navy-dark);overflow-wrap:anywhere;
    }
    .finding summary::-webkit-details-marker {display:none}
    .finding summary::before {content:"";width:7px;height:7px;border:solid var(--primary);border-width:0 2px 2px 0;transform:rotate(-45deg)}
    .finding summary:focus-visible {outline-offset:-4px}
    .finding summary:hover,.finding[open] summary {background:var(--surface)}
    .finding[open] summary {border-bottom:1px solid var(--line)}
    .finding[open] summary::before {transform:rotate(45deg)}
    .finding-meta {display:flex;align-items:center;gap:5px;flex-wrap:wrap;justify-content:flex-end}
    .article-chip,.review-chip {
      display:inline-block;padding:2px 6px;border-radius:4px;color:var(--navy);background:var(--tint);
      font-size:.73rem;font-weight:650;line-height:1.4;
    }
    .review-chip {background:var(--surface)}
    .finding-body {display:grid;gap:10px;padding:12px}
    .quotegrid,.diff-values {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
    .quotegrid.single {grid-template-columns:1fr}
    .diff-values .source {grid-column:2;padding-inline:9px}
    .quote,.diff-value {min-width:0;border:1px solid var(--line);border-radius:6px;overflow:hidden}
    .ql {padding:5px 9px;background:var(--tint);color:var(--navy);font-size:.79rem;font-weight:700}
    .qt,.diff-value {padding:8px 9px;white-space:pre-wrap;overflow-wrap:anywhere}
    .qt {max-height:235px;overflow:auto}
    .hl {background:#f9e3af;color:#493412;border-radius:3px;box-decoration-break:clone}
    .diff-title {margin-bottom:3px;color:var(--muted);font-size:.81rem;font-weight:700}
    .diff-value {background:var(--surface)}
    .reason,.source,.finding-note {color:var(--muted);font-size:.87rem;overflow-wrap:anywhere}
    .feedback {display:flex;flex-wrap:wrap;gap:6px;padding-top:10px;border-top:1px solid var(--line)}
    .feedback button {min-height:38px;padding:6px 10px;font-size:.84rem}
    .feedback .good {color:var(--navy);border-color:var(--outline);background:var(--tint)}
    .feedback .danger {color:var(--red);border-color:#c99aa2;background:#fff5f5}
    .feedback .warn {color:var(--amber);border-color:#cfb576;background:#fff7e5}
    .feedback .good:hover:not(:disabled) {background:#d8e5f2}
    .feedback .danger:hover:not(:disabled) {background:#f8e5e7}
    .feedback .warn:hover:not(:disabled) {background:#f8ebc8}
    .feedback button[aria-pressed=true] {outline:2px solid currentColor;outline-offset:-2px}
    .review-export {display:flex;justify-content:flex-end;margin-top:10px}
    .review-error {color:var(--red);margin:0;font-size:.85rem}
    .feedback textarea {flex:1 1 155px;min-width:0;min-height:38px;padding:6px 8px;border:1px solid var(--outline);border-radius:6px;resize:vertical}
    .empty {
      display:grid;place-items:center;min-height:106px;padding:20px 12px;color:var(--muted);text-align:center;
      background:var(--surface);border:1px dashed var(--outline);border-radius:7px;
    }
    .quality h3 {color:var(--navy);font-size:.96rem}
    .stats {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:7px}
    .stat {background:#fff;border:1px solid var(--line);border-radius:6px;padding:5px 8px;overflow-wrap:anywhere}
    .stat span,.stat strong {display:block}
    .stat span {font-size:.75rem;color:var(--muted)}
    .stat strong {color:var(--navy);font-size:1.17rem;font-variant-numeric:tabular-nums}
    .stat:nth-child(2) strong {color:var(--red)}
    .stat:nth-child(3) strong {color:var(--amber)}
    .settings-card {max-width:680px;margin:auto;padding:20px var(--pane-pad);border-top:3px solid var(--navy)}
    .settings-card h2 {color:var(--navy)}
    .settings-card p,.settings-card label {display:block;margin-top:9px}
    .progress-block {
      display:flex;align-items:center;gap:14px;padding:10px var(--pane-pad);margin:0 0 12px;
      border:1px solid var(--outline);border-radius:7px;background:var(--surface);color:var(--navy);font-weight:650;
    }
    .progress-track {position:relative;overflow:hidden;flex:1;height:6px;border-radius:6px;background:#ccdbe9;min-width:60px}
    .progress-track::after {content:"";position:absolute;inset:0 auto 0 0;width:32%;border-radius:inherit;background:var(--primary);animation:progress-slide 1.25s ease-in-out infinite alternate}
    @keyframes progress-slide {from{transform:translateX(-30%)}to{transform:translateX(230%)}}
    @media(prefers-reduced-motion:reduce) {.progress-track::after{animation:none;width:55%}}
    @media(min-width:881px) and (max-height:820px) {
      .header-inner {min-height:70px}
      .page-heading {padding-block:22px 19px}
      #editor {min-height:210px;height:clamp(210px,calc(100svh - 470px),350px)}
    }
    @media(max-width:880px) {
      .workspace-grid {grid-template-columns:1fr}
      .results {flex:0 1 auto;contain:none;min-height:145px;max-height:55vh}
    }
    @media(max-width:560px) {
      .header-inner {flex-wrap:wrap;gap:10px}
      .app-header nav {gap:8px}
      .language {gap:6px}
      .language span {position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
      .page-heading {padding-block:23px 19px}
      .stats {grid-template-columns:repeat(2,minmax(0,1fr))}
      .quotegrid,.diff-values {grid-template-columns:1fr}
      .diff-values .source {grid-column:1}
      .tab {gap:3px;font-size:.78rem}
      .tab-count {min-width:18px;height:18px}
      .finding summary {grid-template-columns:10px minmax(0,1fr);gap:6px}
      .finding-meta {grid-column:2;justify-content:flex-start}
    }
  </style>
</head>
<body>
  <header class="app-header">
    <div class="header-inner">
      <strong class="brand"><span class="brand-mark" aria-hidden="true">AG</span>AssertionGen MK</strong>
      <nav aria-label="Главна навигација">
        <a class="action-link" id="workspaceLink" href="/" __SHOW_SETTINGS__>Работен простор</a>
        <a class="action-link" id="settingsLink" href="/settings" __SHOW_WORKSPACE__>Поставки</a>
        <button type="button" class="action-link" id="infoBtn" aria-haspopup="dialog" aria-controls="infoDialog">Info</button>
        <label class="language" for="uiLanguage"><span>Јазик на интерфејсот</span> <select id="uiLanguage"><option value="mk">Македонски</option><option value="sr">Srpski</option></select></label>
      </nav>
    </div>
  </header>
  <dialog class="info-dialog" id="infoDialog" aria-labelledby="infoTitle">
    <header class="info-header">
      <h2 id="infoTitle">За AssertionGen MK</h2>
      <form method="dialog"><button type="submit" autofocus>Затвори</button></form>
    </header>
    <div class="info-body">
      <section class="info-section" aria-labelledby="infoSources">
        <h3 id="infoSources">Извори и опфат на корпусот</h3>
        <dl class="info-metrics">
          <div><dt>увезени акти</dt><dd>16.433</dd></div>
          <div><dt>текстуални единици</dt><dd>160.476</dd></div>
          <div><dt>членски единици</dt><dd>130.653</dd></div>
          <div><dt>вектори во локалниот семантички индекс (multilingual MiniLM)</dt><dd>130.653</dd></div>
        </dl>
        <p>Пресек на Lexifina од 9 ноември 2026 година, дополнет со пет прописи од официјални изданија. При увозот се прескокнати 3.636 акти означени како укинати.</p>
        <p>Базата чува текст на членови и други делови од актите. Структурираните норми се извлекуваат од предлогот при анализа.</p>
        <p><a href="https://github.com/lexifina/north-macedonia-law/tree/85e022cfcc83d67695dcbdadf88f85bfff5cf03e" target="_blank" rel="noopener noreferrer">Пресек на Lexifina</a> · <a href="https://ldbis.pravda.gov.mk/" target="_blank" rel="noopener noreferrer">Официјална база ЛДБИС</a></p>
      </section>
      <section class="info-section" aria-labelledby="infoPipeline">
        <h3 id="infoPipeline">Фази на обработка (RAG)</h3>
        <h4 class="info-flow-title">Подготовка на референтната база</h4>
        <ol class="info-flow" role="list">
          <li><strong>Извори</strong><small>Lexifina и официјални дополнувања</small></li>
          <li><strong>Увоз на актите</strong><small>Текст, верзии, статуси и врски до изворите</small></li>
          <li><strong>Индексирање</strong><small>SQLite FTS5 за пребарување на целосен текст</small></li>
        </ol>
        <h4 class="info-flow-title">Анализа на предлогот</h4>
        <ol class="info-flow" role="list">
          <li><strong>Учитување</strong><small>TXT, DOCX, текстуален PDF или внесен текст</small></li>
          <li><strong>Извлекување норми</strong><small>Членови, рокови, обврски и услови</small></li>
          <li><strong>Пребарување</strong><small>Референтни одредби од FTS5, рангирани со BM25</small></li>
          <li><strong>Проверки</strong><small>Споредба на одредби со правила. Паралелна формална проверка на предлогот.</small></li>
          <li><strong>Наоди и преглед</strong><small>Цитати, одлуки на правникот и извоз во Word</small></li>
        </ol>
        <p class="info-llm"><strong>Опционална LLM проверка.</strong> По локалната анализа, моделот проверува до четири веќе пронајдени одредби по член. Во поставките може да се вклучи и дополнително извлекување норми со LLM.</p>
      </section>
      <section class="info-section" aria-labelledby="infoConflictTypes">
        <h3 id="infoConflictTypes">Видови судири во регистарот</h3>
        <div class="info-conflict-groups">__INFO_CONFLICTS__</div>
      </section>
      <p class="info-author"><strong>Автор</strong> · Бранко Тадиќ, 2026 (врз основа на пилот-платформата assertionGen за српски јазик)</p>
    </div>
  </dialog>
  <main class="workspace" __SHOW_WORKSPACE__>
    <div class="page-heading"><h1>Анализа на предлог-пропис</h1><span id="status" class="status" role="status">Нема започната анализа</span></div>
    <div class="progress-block" id="progressBlock" hidden>
      <span id="progressLabel">Се анализира документот</span><div class="progress-track" role="progressbar" aria-labelledby="progressLabel"></div>
    </div>
    <div class="workspace-grid">
      <section class="pane document-pane">
        <div class="pane-head"><h2>Документ за анализа</h2><p class="muted">Изберете датотека или внесете го текстот.</p></div>
        __CORPUS_NOTICE__
        <div class="file-row">
          <div class="file-control"><label class="pick-file" for="file">Отвори документ</label><input id="file" aria-label="Отвори документ" type="file" accept=".txt,.docx,.pdf"></div>
          <div id="fileName" class="file-name">Нема избрана датотека</div>
        </div>
        <div class="editor-wrap"><textarea id="editor" aria-label="Текст на предлогот" placeholder="Залепете го текстот на предлогот или изберете датотека…" spellcheck="false"></textarea></div>
        <div class="prep-meta" id="prepMeta"></div>
        <div class="editor-actions">
          <button id="saveTextBtn" type="button" data-desktop="__DESKTOP_SAVE__" disabled>Зачувај како TXT</button>
          <button id="analyzeBtn" type="button" class="primary" data-corpus-ready="__CORPUS_READY__" disabled>Откривање судири</button>
        </div>
        <details class="history-panel">
          <summary>Претходни анализи</summary>
          <div class="history" id="history"></div>
        </details>
      </section>
      <section class="pane results-pane">
        <div class="pane-head"><h2>Наоди од анализата</h2><p class="muted">Македонска референтна база</p></div>
        <div class="analysis-summary" id="analysisSummary" hidden></div>
        <div class="stale-notice" id="staleNotice" hidden>Текстот е изменет. Започнете нова проверка за да ги ажурирате наодите.</div>
        <div class="tabs" role="tablist" aria-label="Наоди од анализата">
          <button id="tabConflicts" role="tab" class="tab active" data-tab="conflicts" aria-selected="true" aria-controls="results"><span>Веројатни судири</span><span class="tab-count" hidden></span></button>
          <button id="tabCandidates" role="tab" class="tab" data-tab="candidates" aria-selected="false" aria-controls="results" tabindex="-1"><span>За проверка</span><span class="tab-count" hidden></span></button>
          <button id="tabFormal" role="tab" class="tab" data-tab="formal" aria-selected="false" aria-controls="results" tabindex="-1"><span>Формални наоди</span><span class="tab-count" hidden></span></button>
        </div>
        <div class="results" id="results" role="tabpanel" aria-labelledby="tabConflicts" tabindex="0"><div class="empty">Наодите ќе се прикажат тука.</div></div>
        <section class="quality" aria-labelledby="statsTitle">
          <h3 id="statsTitle">Оценки на наодите</h3>
          <div class="stats" aria-live="polite">
            <div class="stat"><span>Потврдено</span><strong id="confirmedCount">0</strong></div>
            <div class="stat"><span>Отфрлено</span><strong id="rejectedCount">0</strong></div>
            <div class="stat"><span>Дополнителна проверка</span><strong id="uncertainCount">0</strong></div>
            <div class="stat"><span>Нема оценка</span><strong id="unratedCount">0</strong></div>
          </div>
          <div class="review-export" id="wordExport" hidden><button type="button" id="saveDocxBtn">Зачувај како .DOCX</button></div>
        </section>
      </section>
    </div>
  </main>
  <main class="workspace" __SHOW_SETTINGS__>
    <div class="page-heading"><h1>Поставки</h1></div>
    <section class="settings-card">
      <h2>Автоматска анализа</h2>
      <p>Основната анализа се извршува локално.</p>
      <label><input type="checkbox" id="useOpenAI" __OPENAI_DISABLED__> Дополнителна LLM проверка</label>
      <p class="muted">Кога е вклучена, извадоци од предлогот и референтните одредби се испраќаат до надворешен LLM сервис. Новите наоди се прикажуваат во „За проверка“.</p>
      <label><input type="checkbox" id="extractNorms" disabled> Експериментално извлекување на норми пред споредба</label>
      <p class="muted">Извлекувањето ги издвојува обврзниците, роковите, условите и исклучоците со цитати. Бара дополнителен LLM повик за секој проверен член.</p>
      <p class="muted" __OPENAI_KEY_NOTICE__>API клучот за LLM сервисот не е поставен.</p>
    </section>
  </main>
  <script>
    let current=null, tab="conflicts";
    const $=id=>document.getElementById(id);
    const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
    const normToken=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/đ/g,"dj").replace(/[^\p{L}\p{N}%]+/gu," ").trim();
    function diffTokenSet(a,b){
      const ta=normToken(a).split(/\s+/).filter(x=>(x.length>3||/^\d+$/.test(x)));
      const tb=new Set(normToken(b).split(/\s+/).filter(Boolean));
      return new Set(ta.filter(x=>!tb.has(x)));
    }
    function phrasePatterns(phrases){
      return (phrases||[]).filter(Boolean).map(p=>String(p).trim()).filter(Boolean).sort((a,b)=>b.length-a.length);
    }
    function highlightPhrases(text, phrases){
      let html=esc(text||"");
      for(const phrase of phrasePatterns(phrases)){
        const escaped=phrase.replace(/[.*+?^${}()|[\]\\]/g,"\\$&").replace(/\s+/g,"\\s+");
        html=html.replace(new RegExp(`(^|[^\\p{L}\\p{N}])(${escaped})(?=$|[^\\p{L}\\p{N}])`,"giu"),(m,prefix,hit)=>`${prefix}<mark class="hl">${hit}</mark>`);
      }
      return html;
    }
    function deadlinePhrase(value){
      if(value===null || value===undefined || value==="") return "";
      return [`${value} дена`, `${value} ден`, `${value} dana`];
    }
    function highlightText(text, ownDiff, otherDiff, phrases=[]){
      if((phrases||[]).length){
        const highlighted=highlightPhrases(text, phrases);
        if(highlighted!==esc(text||"")) return highlighted;
      }
      const own=String(ownDiff||text||""), other=String(otherDiff||"");
      const changed=diffTokenSet(own, other);
      if(!changed.size) return esc(text||"");
      return esc(text||"").replace(/([\p{L}\p{N}%]+)/gu,(m)=>{
        const n=normToken(m);
        return changed.has(n)?`<mark class="hl">${esc(m)}</mark>`:esc(m);
      });
    }
    function highlightHints(it){
      const deadline=(it.slot_diffs||[]).find(x=>x.slot==="deadline_days");
      if(deadline) return {proposal:deadlinePhrase(deadline.proposal) || [], existing:deadlinePhrase(deadline.existing) || []};
      return {proposal:[], existing:[]};
    }
    function sourceDiff(it){
      const d=(it.slot_diffs||[]).find(x=>x.slot==="deadline_text") || (it.slot_diffs||[]).find(x=>x.slot==="time") || (it.slot_diffs||[]).find(x=>x.slot==="source_text") || (it.slot_diffs||[]).find(x=>x.slot==="object.normalized") || null;
      return d || {};
    }
    async function api(url, opts={}) {
      const requestUrl=new URL(url, location.origin);
      requestUrl.searchParams.set("lang",document.documentElement.lang);
      const r=await fetch(requestUrl, opts); const d=await r.json().catch(()=>({error:"Неважечки одговор од серверот"}));
      if(!r.ok) throw new Error(d.error||r.statusText); return d;
    }
    const statusLabels={loading:"Се подготвува документот", saved:"Текстот е зачуван", download:"Започна преземањето", idle:"Нема започната анализа", prepared:"Подготвено за анализа", running:"Се анализира документот", running_llm:"LLM ги проверува кандидатите", done:"Анализата заврши", error:"Анализата не успеа"};
    function setStatus(status, description=""){
      const el=$("status");
      const label=statusLabels[status] || statusLabels.idle;
      el.textContent=description ? `${label} · ${description}` : label;
      el.className="status "+(status||"");
      $("progressLabel").textContent=el.textContent;
    }
    function normalized(){return current?.report?.ui_normalized || {conflicts:[],candidates:[],formal:[]};}

    const feedbackLabels={confirmed:"Потврдено", false_positive:"Отфрлено", uncertain:"Дополнителна проверка"};
    const editor=$("editor"), fileInput=$("file"), languageSelect=$("uiLanguage");
    const tabs=[...document.querySelectorAll(".tab")];
    const workspace=location.pathname!=="/settings";
    let busy=false, loadedText="", feedbackPending=false, exporting=false;
    const draftKey="assertiongen-workspace-draft-v2";
    const openAIKey="assertiongen-mk-openai-review";
    const extractionKey="assertiongen-mk-openai-extraction";
    const openAISetting=$("useOpenAI");
    const extractionSetting=$("extractNorms");
    function openAIEnabled(){return !openAISetting.disabled&&localStorage.getItem(openAIKey)==="1";}
    function refreshOpenAISettings(){
      openAISetting.checked=openAIEnabled();
      extractionSetting.disabled=!openAISetting.checked;
      extractionSetting.checked=openAISetting.checked&&localStorage.getItem(extractionKey)==="1";
    }
    refreshOpenAISettings();
    openAISetting.onchange=()=>{
      localStorage.setItem(openAIKey,openAISetting.checked?"1":"0");
      refreshOpenAISettings();
    };
    extractionSetting.onchange=()=>localStorage.setItem(extractionKey,extractionSetting.checked?"1":"0");

    function dirty(){return editor.value!==loadedText;}
    function updateControls(){
      const hasText=Boolean(editor.value.trim());
      $("analyzeBtn").disabled=busy||feedbackPending||!hasText||$("analyzeBtn").dataset.corpusReady!=="true";
      $("saveTextBtn").disabled=busy||exporting||!hasText;
      fileInput.disabled=busy||feedbackPending;
      editor.readOnly=busy;
      languageSelect.disabled=busy||feedbackPending;
      $("staleNotice").hidden=!current?.report||!dirty();
      $("wordExport").hidden=!(current?.has_docx_source&&current?.status==="done");
      $("saveDocxBtn").disabled=busy||feedbackPending||exporting||dirty();
      for(const button of $("results").querySelectorAll("[data-verdict]")){
        button.disabled=busy||dirty()||feedbackPending;
      }
    }

    function selectTab(button, focus=false){
      tab=button.dataset.tab;
      for(const item of tabs){
        const active=item===button;
        item.classList.toggle("active",active);
        item.setAttribute("aria-selected",String(active));
        item.tabIndex=active?0:-1;
      }
      $("results").setAttribute("aria-labelledby",button.id);
      if(focus) button.focus();
      renderResults();
    }

    function renderStats(){
      const counts={confirmed:0,false_positive:0,uncertain:0,unrated:0};
      for(const item of Object.values(normalized()).filter(Array.isArray).flat()){
        const verdict=current?.feedback?.[item.id]?.verdict;
        counts[verdict in feedbackLabels?verdict:"unrated"]++;
      }
      for(const [verdict,id] of Object.entries({confirmed:"confirmedCount",false_positive:"rejectedCount",uncertain:"uncertainCount",unrated:"unratedCount"})){
        $(id).textContent=counts[verdict];
      }
    }

    function sourceLink(value,label){
      try{
        const url=new URL(value);
        return url.protocol==="https:" ? `<a href="${esc(url.href)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : "";
      }catch{return "";}
    }

    function findingHtml(item,open,notes){
      const feedback=current?.feedback?.[item.id];
      const formal=item.kind==="formal";
      const diff=sourceDiff(item), hints=highlightHints(item);
      if(diff.slot==="deadline_text"){
        const changedEvent=(item.slot_diffs||[]).find(slot=>slot.slot==="deadline_start_event");
        const primary=changedEvent||diff;
        hints.proposal=[primary.proposal];hints.existing=[primary.existing];
      }
      const proposal=highlightText(item.proposal_quote,diff.proposal,diff.existing,hints.proposal);
      const source=highlightText(item.existing_quote,diff.existing,diff.proposal,hints.existing);
      const reference=[item.existing_title||item.existing_doc_id,
        item.existing_article?`Чл. ${item.existing_article}`:"",item.corpus_status_label].filter(Boolean).map(esc).join(" · ");
      const links=[sourceLink(item.source_path,"Изворен член"),sourceLink(item.official_url,"Службен извор")].filter(Boolean).join(" · ");
      const citation=[reference,links].filter(Boolean).join(" · ");
      const quotes=`<div class="quotegrid ${formal?"single":""}">
        <div class="quote"><div class="ql">Предлог</div><div class="qt">${proposal||"—"}</div></div>
        ${formal?"":`<div class="quote"><div class="ql">Референтна одредба${citation?"*":""}</div><div class="qt">${source||"—"}</div></div>`}
      </div>`;
      const diffs=(item.slot_diffs||[]).map(slot=>`<div>
        <div class="diff-title">${esc(slot.slot_label||slot.slot)}</div>
        <div class="diff-values"><div class="diff-value">${esc(slot.proposal||"—")}</div><div class="diff-value">${esc(slot.existing||"—")}</div></div>
      </div>`).join("");
      const note=notes.get(item.id)??feedback?.note??"";
      const buttons=[["confirmed","good","Потврди"],["false_positive","danger","Отфрли"],["uncertain","warn","Дополнителна проверка"]];
      return `<details class="finding ${formal?"formal":item.severity==="red"?"red":"yellow"}" data-id="${esc(item.id)}" data-kind="${esc(item.kind)}" ${open?"open":""}>
        <summary><span class="finding-title">${esc(item.type_label||item.type||"Наод")}</span>
          <span class="finding-meta">
            ${item.proposal_article?`<span class="article-chip">Чл. ${esc(item.proposal_article)}</span>`:""}
            ${feedback?`<span class="review-chip">${esc(feedbackLabels[feedback.verdict])}</span>`:""}
          </span>
        </summary>
        <div class="finding-body">
          ${formal?(item.detail?`<p class="reason">${esc(item.reason)}: ${esc(item.detail)}</p>`:""):`<p class="reason">${esc(item.reason||"")}</p>`}
          ${quotes}${diffs}
          ${!formal&&citation?`<div class="diff-values"><p class="source">* ${citation}</p></div>`:""}
          <p class="review-error" role="alert" hidden></p>
          <div class="feedback">
            ${buttons.map(([verdict,style,label])=>`<button type="button" class="${style}" data-verdict="${verdict}" aria-pressed="${feedback?.verdict===verdict}">${label}</button>`).join("")}
            <textarea rows="1" aria-label="Забелешка" placeholder="Забелешка">${esc(note)}</textarea>
          </div>
        </div>
      </details>`;
    }

    function renderResults(preserve=false){
      const root=$("results"), report=current?.report, summary=$("analysisSummary"), buckets=normalized();
      const opened=new Set(), notes=new Map(), scroll=root.scrollTop;
      if(preserve) for(const block of root.querySelectorAll(".finding")){
        if(block.open) opened.add(block.dataset.id);
        notes.set(block.dataset.id,block.querySelector(".feedback textarea").value);
      }
      summary.hidden=!report?.corpus;
      if(report?.corpus){
        summary.textContent=`Членови: ${report.summary.articles} · Пресек на корпусот: ${report.corpus.source_as_of.slice(0,10)}`;
      }
      for(const button of tabs){
        const count=button.querySelector(".tab-count");
        count.hidden=!report;
        count.textContent=buckets[button.dataset.tab]?.length||0;
      }
      const items=buckets[tab]||[];
      const empty=report?"Нема наоди во оваа категорија.":"Наодите ќе се прикажат тука.";
      root.innerHTML=items.length
        ? items.map(item=>findingHtml(item,opened.has(item.id),notes)).join("")
        : `<p class="empty">${empty}</p>`;
      if(preserve) root.scrollTop=scroll;
      renderStats();
      updateControls();
    }

    function renderAnalysis(row){
      current=row;
      editor.value=row.original_text??row.cleaned_text??"";
      loadedText=editor.value;
      $("fileName").textContent=row.filename||"Внесен текст";
      const prep=row.preprocessing||{};
      const warnings=prep.warnings?.length?` · ${prep.warnings.join(" | ")}`:"";
      $("prepMeta").textContent=`Членови: ${prep.article_count||0}${warnings}`;
      const review=row.report?.llm_review;
      const reviewNotice=review?.status==="unavailable"?"LLM проверката не е достапна. Локалните наоди се прикажани."
        :review?.status==="partial"?"LLM проверката е делумна. Локалните наоди се прикажани.":"";
      setStatus(row.status,row.error||reviewNotice);
      renderResults();
    }

    function setBusy(active){
      busy=active;
      $("progressBlock").hidden=!active;
      $("results").setAttribute("aria-busy",String(active));
      updateControls();
    }

    async function prepareFile(file){
      if(!file||busy||feedbackPending) return;
      if(dirty()&&!confirm("Да се замени текстот во уредувачот со избраната датотека?")) return;
      setBusy(true);
      setStatus("loading");
      try{
        const form=new FormData();
        form.append("file",file);
        renderAnalysis(await api("/api/analyses",{method:"POST",body:form}));
        loadHistory();
      }catch(error){setStatus("error",error.message);}
      finally{setBusy(false);}
    }

    async function analyze(){
      const text=editor.value;
      if(busy||feedbackPending||!text.trim()) return;
      setBusy(true);
      setStatus("running");
      let timer;
      try{
        if(!current||dirty()){
          current=await api("/api/analyses",{
            method:"POST",headers:{"Content-Type":"application/json"},
            body:JSON.stringify({text,filename:current?.filename||"",title:current?.title||"Нов предлог",source_id:current?.id||""})
          });
        }
        const id=current.id;
        timer=setInterval(async()=>{
          try{
            const progress=await api(`/api/analyses/${id}/progress`);
            if(busy&&current?.id===id&&["running","running_llm"].includes(progress.status)){
              setStatus(progress.status,progress.candidate?`${progress.candidate} / ${progress.candidate_total}`:"");
            }
          }catch{}
        },1000);
        const result=await api(`/api/analyses/${id}/analyze`,{
          method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({use_openai:openAIEnabled(),extract_norms:extractionSetting.checked})
        });
        if(result.report){
          const findings=result.report.ui_normalized;
          const firstTab=["conflicts","candidates","formal"].find(key=>findings[key]?.length)||"conflicts";
          selectTab(tabs.find(button=>button.dataset.tab===firstTab));
        }
        renderAnalysis(result);
        loadHistory();
      }catch(error){setStatus("error",error.message);}
      finally{clearInterval(timer);setBusy(false);}
    }

    async function exportText(){
      const content=editor.value;
      if(!content.trim()) return;
      const stem=(current?.filename||"Нов предлог").replace(/\.(txt|docx|pdf)$/i,"");
      const name=`${stem}.txt`;
      const blob=new Blob([content],{type:"text/plain;charset=utf-8"});
      if($("saveTextBtn").dataset.desktop==="true"){
        exporting=true;
        updateControls();
        try{
          const saved=await api("/api/export-txt",{
            method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:content,name})
          });
          if(saved.saved) setStatus("saved");
          return;
        }catch{
          // Continue with the browser download when the local dialog is unavailable.
        }finally{
          exporting=false;
          updateControls();
        }
      }
      if(typeof window.showSaveFilePicker==="function"){
        let handle;
        try{
          handle=await window.showSaveFilePicker({
            suggestedName:name,types:[{description:"Текстуална датотека",accept:{"text/plain":[".txt"]}}]
          });
        }catch(error){
          if(error.name==="AbortError") return;
          if(!["SecurityError","NotAllowedError"].includes(error.name)){setStatus("error",error.message);return;}
        }
        if(handle){
          try{
            const writable=await handle.createWritable();
            await writable.write(blob);
            await writable.close();
            setStatus("saved");
          }catch(error){setStatus("error",error.message);}
          return;
        }
      }
      const url=URL.createObjectURL(blob);
      const anchor=document.createElement("a");
      anchor.href=url;anchor.download=name;document.body.append(anchor);anchor.click();anchor.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
      setStatus("download");
    }

    async function exportDocx(){
      if($("saveDocxBtn").disabled||!current?.has_docx_source) return;
      exporting=true;
      updateControls();
      try{
        const url=new URL(`/api/analyses/${current.id}/review.docx`,location.origin);
        url.searchParams.set("lang",document.documentElement.lang);
        const result=await fetch(url);
        if(!result.ok) throw new Error((await result.json()).error);
        const fileUrl=URL.createObjectURL(await result.blob());
        const anchor=document.createElement("a");
        anchor.href=fileUrl;
        anchor.download=(current.filename||"Предлог").replace(/\.docx$/i,"")+"_review.docx";
        document.body.append(anchor);
        anchor.click();
        anchor.remove();
        setTimeout(()=>URL.revokeObjectURL(fileUrl),30000);
        setStatus("download");
      }catch(error){setStatus("error",error.message);}
      finally{exporting=false;updateControls();}
    }

    async function sendFeedback(button){
      if(busy||dirty()||feedbackPending||!current) return;
      const card=button.closest(".finding");
      const note=card.querySelector(".feedback textarea").value;
      const feedbackError=card.querySelector(".review-error");
      feedbackError.hidden=true;
      feedbackPending=true;
      updateControls();
      try{
        current=await api(`/api/analyses/${current.id}/feedback`,{
          method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({finding_id:card.dataset.id,kind:card.dataset.kind,verdict:button.dataset.verdict,note})
        });
        renderResults(true);
        const next=[...$("results").querySelectorAll("[data-verdict]")].find(b=>b.closest(".finding")?.dataset.id===card.dataset.id&&b.dataset.verdict===button.dataset.verdict);
        feedbackPending=false;
        updateControls();
        next?.focus({preventScroll:true});
      }catch(error){
        feedbackError.textContent=error.message;
        feedbackError.hidden=false;
      }finally{feedbackPending=false;updateControls();}
    }

    async function loadHistory(){
      try{
        const history=await api("/api/analyses");
        $("history").innerHTML=history.analyses.map(row=>`<button type="button" data-id="${esc(row.id)}">
          <strong>${esc(row.title)}</strong><span class="muted">${esc(new Date(row.updated_at).toLocaleString("mk-MK"))}</span>
        </button>`).join("");
      }catch{}
    }

    async function openAnalysis(id){
      renderAnalysis(await api(`/api/analyses/${id}`));
    }

    function rememberDraft(){
      sessionStorage.setItem(draftKey,JSON.stringify({text:editor.value,id:current?.id,tab}));
    }

    async function restoreDraft(){
      const raw=sessionStorage.getItem(draftKey);
      if(!raw) return;
      sessionStorage.removeItem(draftKey);
      try{
        const saved=JSON.parse(raw);
        if(saved.id) await openAnalysis(saved.id).catch(()=>null);
        editor.value=saved.text??"";
        selectTab(tabs.find(button=>button.dataset.tab===saved.tab)||tabs[0]);
      }catch{}
    }

    const language=document.documentElement.lang;
    for(const id of ["settingsLink","workspaceLink"]){
      const anchor=$(id);
      const url=new URL(anchor.href);
      url.searchParams.set("lang",language);
      anchor.href=url;
    }
    $("infoBtn").onclick=()=>$("infoDialog").showModal();
    languageSelect.value=language;
    languageSelect.onchange=()=>{
      if(workspace) rememberDraft();
      const url=new URL(location.href);
      url.searchParams.set("lang",languageSelect.value);
      location.assign(url);
    };
    if(workspace){
      $("settingsLink").addEventListener("click",event=>{
        if(busy||feedbackPending) event.preventDefault(); else rememberDraft();
      });
      editor.addEventListener("input",updateControls);
      fileInput.addEventListener("change",()=>{
        const [file]=fileInput.files;
        fileInput.value="";
        prepareFile(file);
      });
      $("analyzeBtn").onclick=analyze;
      $("saveTextBtn").onclick=exportText;
      $("saveDocxBtn").onclick=exportDocx;
      $("results").addEventListener("click",event=>{
        const button=event.target.closest("[data-verdict]");
        if(button) sendFeedback(button);
      });
      $("history").addEventListener("click",event=>{
        const button=event.target.closest("[data-id]");
        if(busy||feedbackPending||!button||(dirty()&&!confirm("Да се отвори претходната анализа и да се замени текстот?"))) return;
        openAnalysis(button.dataset.id).catch(error=>setStatus("error",error.message));
      });
      tabs.forEach((button,index)=>{
        button.onclick=()=>selectTab(button);
        button.onkeydown=event=>{
          const positions={ArrowLeft:(index+tabs.length-1)%tabs.length,ArrowRight:(index+1)%tabs.length,Home:0,End:tabs.length-1};
          if(event.key in positions){event.preventDefault();selectTab(tabs[positions[event.key]],true);}
        };
      });
      restoreDraft();
      loadHistory();
    }
  </script>
</body>
</html>
"""


SERBIAN_INTERFACE_PATTERN = re.compile(
    "|".join(re.escape(key) for key in sorted(SERBIAN["interface"], key=len, reverse=True))
)


def render_info_conflicts() -> dict[str, str]:
    catalog = json.loads(Path(__file__).with_name("ui_conflict_catalog.json").read_text(encoding="utf-8"))
    registry = json.loads(MK_CONFLICT_REGISTRY.read_text(encoding="utf-8"))
    categories: dict[str, list[str]] = defaultdict(list)
    for type_id, entry in registry.items():
        categories[entry["category"]].append(type_id)
    panels = {}
    for language in ("mk", "sr"):
        groups = []
        for category, type_ids in categories.items():
            title = html.escape(catalog["categories"].get(category, {}).get(language, category))
            items = "".join(
                f'<li>{html.escape(catalog["types"].get(type_id, {}).get(language, type_id))}</li>'
                for type_id in type_ids
            )
            groups.append(
                '<details class="info-conflict-group">'
                f'<summary>{title} <span class="info-group-count">({len(type_ids)})</span></summary>'
                f'<ul>{items}</ul></details>'
            )
        panels[language] = "".join(groups)
    return panels


INFO_CONFLICTS = render_info_conflicts()


def render_html(*, settings: bool = False) -> str:
    indexed, ready = corpus_status()
    openai_available = bool(credentials()[0])
    message = ANALYSIS_PENDING if indexed else CORPUS_PENDING
    notice = "" if ready else f'<div class="corpus-notice">{message}</div>'
    page = (
        HTML.replace("__UI_LANGUAGE__", UI_LANGUAGE.get())
        .replace("__CORPUS_NOTICE__", notice)
        .replace("__CORPUS_READY__", "true" if ready else "false")
        .replace("__DESKTOP_SAVE__", "true" if os.name == "nt" else "false")
        .replace("__PAGE_TITLE__", "Поставки" if settings else "Анализа на предлог-пропис")
        .replace("__SHOW_WORKSPACE__", "hidden" if settings else "")
        .replace("__SHOW_SETTINGS__", "" if settings else "hidden")
        .replace("__OPENAI_DISABLED__", "" if openai_available else "disabled")
        .replace("__OPENAI_KEY_NOTICE__", "hidden" if openai_available else "")
    )
    language = UI_LANGUAGE.get()
    if language == "sr":
        page = SERBIAN_INTERFACE_PATTERN.sub(lambda match: SERBIAN["interface"][match[0]], page)
    return page.replace("__INFO_CONFLICTS__", INFO_CONFLICTS[language])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local AssertionGen UI.")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    RUN_ROOT.mkdir(exist_ok=True)
    with db_connect() as con:
        con.execute(
            "UPDATE analyses SET status = 'error', error = ? WHERE status IN ('running', 'running_llm')",
            ("Анализата беше прекината.",),
        )
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"UI running at http://{args.host}:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping UI.", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
