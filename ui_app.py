#!/usr/bin/env python3
"""Local P0 web UI for proposal conflict/formal analysis.

Run:
    python ui_app.py

Open:
    http://127.0.0.1:8787/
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
import time
import uuid
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree

from pair_model_runtime import DEFAULT_PAIR_STACK_SERVICE_URL


APP_DB = Path("ui_analyses.db")
RUN_ROOT = Path("ui_runs")
ASSERTION_DB = Path("legal_assertions.db")
HOST = "127.0.0.1"
PORT = 8787
PAIR_STACK_SERVICE_URL = os.getenv("PAIR_STACK_SERVICE_URL", DEFAULT_PAIR_STACK_SERVICE_URL)
PAIR_STACK_SERVICE_PROC: subprocess.Popen[str] | None = None
APP_ALGORITHM_VERSION = "ui-pipeline-2026-07-02.5"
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
    "conflict": "konflikt",
    "needs_verifier": "kandidat za proveru",
    "needs_review": "potrebna provera",
    "uncertain": "neizvesno",
    "no_final_conflict": "nije potvrđen konflikt",
    "verifier_error": "greška LLM provere",
    "strong_candidate": "jak kandidat",
    "rule": "pravilo",
    "verifier": "LLM provera",
    "pair_model": "pair model",
    "verify": "provera",
    "auto_final": "automatska odluka",
    "high_precision_rule_auto_accepted": "automatski prihvaćen nalaz visokog poverenja",
    "candidate_requires_verifier": "potrebna je LLM ili ručna provera kandidata",
    "verifier_conflict_passed_final_gate": "LLM je potvrdio konflikt i nalaz je prošao završnu proveru",
    "verifier_did_not_return_conflict": "LLM nije potvrdio konflikt",
    "rule_requires_verifier": "pravilo zahteva dodatnu proveru",
    "self_referential_implementing_deadline_different_act": "rok za donošenje propisa odnosi se na drugi, samoreferencijalni akt",
    "applicability_score_below_0.7": "ocena primenljivosti je ispod praga 0.7",
    "material_norm_text_changed": "materijalna izmena norme",
    "definition_changed": "promenjena definicija",
    "changed_norm_subject": "promenjena rola/adresat norme",
    "changed_competent_institution": "promenjena nadležna institucija",
    "competence_transfer": "preneta ili promenjena nadležnost",
    "deadline_conflict": "konflikt roka",
    "sanction_changed": "promenjena sankcija",
    "contradictory_obligation": "kontradiktorna obaveza",
    "obligation_to_prohibition": "obaveza nasuprot zabrani",
    "permission_to_prohibition": "dozvola nasuprot zabrani",
    "prohibition_to_permission": "zabrana nasuprot dozvoli",
    "condition_removed": "uklonjen uslov",
    "exception_removed": "uklonjen izuzetak",
    "source_text": "tekst norme",
    "numeric_signature": "brojčane vrednosti",
    "text_similarity": "sličnost teksta",
    "deadline_days": "rok u danima",
    "deadline_text": "tekst roka",
    "institution_ids": "institucije",
    "subject": "subjekt/adresat",
    "object.normalized": "predmet norme",
    "norm_polarity": "normativni polaritet",
    "sanction": "sankcija",
    "conditions": "uslovi",
    "exceptions": "izuzeci",
    "article_header_missing_period": "oznaka člana bez tačke",
    "article_numbering_not_starting_at_one": "numeracija članova ne počinje od 1",
    "article_numbering_gap": "preskočen broj člana",
    "article_numbering_duplicate": "dupliran broj člana",
    "broad_classification_under_20_articles": "šire klasifikacije u kratkom propisu",
    "missing_commencement_clause": "nedostaje odredba o stupanju na snagu",
    "missing_explanatory_statement": "nedostaje obrazloženje",
    "effective_date_in_past": "datum primene je u prošlosti",
    "early_commencement_requires_reasoning": "prerano stupanje na snagu traži obrazloženje",
}

DISPLAY_TEXTS = {
    "Material norm text differs for a highly similar proposal/existing assertion.": "Materijalni tekst norme razlikuje se od veoma slične važeće norme.",
    "Norm text differs for a highly similar assertion.": "Tekst norme se razlikuje od veoma slične važeće norme.",
    "Numeric values differ.": "Brojčane vrednosti se razlikuju.",
    "Different deadlines for the same obligation/procedure.": "Rokovi se razlikuju za istu obavezu ili postupak.",
    "Deadline differs for the same case.": "Rok se razlikuje za isti pravni slučaj.",
    "Competence assigned to different institutions.": "Nadležnost je dodeljena različitim institucijama.",
    "Competence appears to be transferred to a different institution.": "Nadležnost izgleda preneta na drugu instituciju.",
    "Same/similar norm text assigns the rule to a different subject/addressat.": "Ista ili slična norma dodeljuje pravilo drugom subjektu ili adresatu.",
    "Subject/addressat differs for the same or highly similar norm.": "Subjekt ili adresat se razlikuje kod iste ili veoma slične norme.",
    "Existing condition appears removed.": "Postojeći uslov izgleda uklonjen.",
    "Existing exception appears removed.": "Postojeći izuzetak izgleda uklonjen.",
    "Proposal removes an existing condition.": "Predlog uklanja postojeći uslov.",
    "Proposal removes an existing exception.": "Predlog uklanja postojeći izuzetak.",
    "Different definition content for the same/similar term.": "Sadržaj definicije se razlikuje za isti ili sličan pojam.",
    "Definition content differs.": "Sadržaj definicije se razlikuje.",
    "Different sanction for same/similar violation.": "Sankcija se razlikuje za isti ili sličan prekršaj/povredu.",
    "Sanction differs.": "Sankcija se razlikuje.",
    "Permission/prohibition contradiction.": "Dozvola i zabrana su u kontradikciji.",
    "Permission and prohibition cannot both govern the same case.": "Dozvola i zabrana ne mogu istovremeno važiti za isti slučaj.",
    "Obligation/prohibition contradiction.": "Obaveza i zabrana su u kontradikciji.",
    "Obligation and prohibition collide for the same case.": "Obaveza i zabrana se sudaraju za isti slučaj.",
    "Applicability filter found blocking differences.": "Filter primenljivosti je našao razlike koje blokiraju konflikt.",
    "Existing assertion is not valid on as_of_date.": "Važeća norma nije validna na datum analize.",
    "Proposal and existing assertion have identical normalized source text.": "Predlog i važeća norma imaju isti normalizovani tekst.",
    "No high-precision rule matched.": "Nijedno pravilo visokog poverenja nije pronašlo konflikt.",
    "Proposal adds an exception/special case.": "Predlog dodaje izuzetak ili poseban slučaj.",
    "Proposal appears to add an exception rather than contradict the general rule.": "Predlog izgleda dodaje izuzetak, umesto da protivreči opštem pravilu.",
    "Proposal narrows the case by adding a condition.": "Predlog sužava slučaj dodavanjem uslova.",
    "Proposal appears to regulate a narrower conditioned case.": "Predlog izgleda uređuje uži, uslovljeni slučaj.",
}


def normalize_document_type(value: Any) -> str:
    value = str(value or "").strip()
    return value if value in DOCUMENT_TYPES else "proposal"


def normalize_assertion_mode(value: Any) -> str:
    value = str(value or "").strip()
    return value if value in ASSERTION_MODES else "local_article_fallback"


def display_label(value: Any) -> str:
    text = str(value or "")
    return DISPLAY_LABELS.get(text, text)


def display_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    if text in DISPLAY_TEXTS:
        return DISPLAY_TEXTS[text]
    if text in DISPLAY_LABELS:
        return DISPLAY_LABELS[text]
    match = re.fullmatch(r"applicability_score_below_([0-9.]+)", text)
    if match:
        return f"ocena primenljivosti je ispod praga {match.group(1)}"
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
    paragraphs: list[str] = []
    with zipfile.ZipFile(path) as zf:
        xml_names = ["word/document.xml"]
        xml_names.extend(name for name in zf.namelist() if name.startswith("word/footnotes") and name.endswith(".xml"))
        for name in xml_names:
            if name not in zf.namelist():
                continue
            root = ElementTree.fromstring(zf.read(name))
            for paragraph in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                texts = [
                    node.text or ""
                    for node in paragraph.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")
                ]
                line = "".join(texts).strip()
                if line:
                    paragraphs.append(line)
    return "\n".join(paragraphs)


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on local optional package
        raise RuntimeError("PDF ekstrakcija zahteva pypdf paket. Pokreni: python -m pip install pypdf") from exc
    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    text = "\n\n".join(page for page in pages if page)
    if not text.strip():
        raise RuntimeError("PDF nema tekst koji se može ekstrahovati.")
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
        raise RuntimeError("Iz fajla nije izvučen tekst. Probaj .txt/.docx verziju ili nalepi tekst ručno.")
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
    latin, transliterated = latinize(original)
    cleaned = clean_text(latin)
    articles = article_map(cleaned)
    warnings = []
    if len(cleaned) < 500:
        warnings.append("Tekst je kratak za tipičan predlog propisa.")
    if not articles:
        warnings.append("Nisu detektovani članovi.")
    return cleaned, {
        "transliterated": transliterated,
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
    data["preprocessing"] = json.loads(data.pop("preprocessing_json") or "{}")
    data["analysis_options"] = json.loads(data.pop("analysis_options_json") or "{}")
    data["analysis_options"]["document_type"] = normalize_document_type(data["analysis_options"].get("document_type"))
    data["analysis_options"]["assertion_mode"] = normalize_assertion_mode(data["analysis_options"].get("assertion_mode"))
    data["report"] = json.loads(data["report_json"]) if data.get("report_json") else None
    if not data["report"]:
        report_path = Path(data.get("run_dir") or "") / "conflict_report.json"
        if report_path.exists():
            data["report"] = json.loads(report_path.read_text(encoding="utf-8"))
    if data["report"]:
        data["report"]["ui_normalized"] = normalize_report(data["report"])
    data["feedback"] = {
        item["finding_id"]: row_to_dict(item)
        for item in con.execute("SELECT * FROM feedback WHERE analysis_id = ?", (analysis_id,))
    }
    return data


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
) -> dict[str, Any]:
    cleaned, prep = preprocess_text(original_text)
    prep["warnings"] = list(prep.get("warnings") or []) + list(upload_warnings or [])
    analysis_id = uuid.uuid4().hex[:12]
    now = utc_now()
    options = analysis_options(False, document_type, assertion_mode)
    with db_connect() as con:
        con.execute(
            """
            INSERT INTO analyses (
                id, title, description, filename, original_text, cleaned_text, preprocessing_json,
                status, run_dir, algorithm_version, prompt_version, llm_model, llm_enabled,
                analysis_options_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                "reason": display_text(finding.get("reason") or ""),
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
    analysis_id: str,
    llm_analysis: bool = False,
    document_type: str | None = None,
    assertion_mode: str | None = None,
) -> dict[str, Any]:
    with db_connect() as con:
        analysis = load_analysis(con, analysis_id)
        selected_document_type = normalize_document_type(
            document_type or (analysis.get("analysis_options") or {}).get("document_type")
        )
        selected_assertion_mode = normalize_assertion_mode(
            assertion_mode or (analysis.get("analysis_options") or {}).get("assertion_mode")
        )
        options = analysis_options(llm_analysis, selected_document_type, selected_assertion_mode)
        run_dir = RUN_ROOT / analysis_id
        run_dir.mkdir(parents=True, exist_ok=True)
        proposal_txt = run_dir / "proposal.txt"
        proposal_json = run_dir / "proposal.assertions.json"
        out_json = run_dir / "conflict_report.json"
        out_md = run_dir / "conflict_report.md"
        proposal_txt.write_text(analysis["cleaned_text"], encoding="utf-8")
        if options["assertion_mode"] == "local_article_fallback":
            write_local_proposal_assertions(proposal_json, analysis["cleaned_text"], analysis_id, proposal_txt)
        con.execute(
            """
            UPDATE analyses
            SET status = 'running', error = '',
                algorithm_version = ?, prompt_version = ?, llm_model = ?, llm_enabled = ?,
                analysis_options_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                options["algorithm_version"],
                options["prompt_version"],
                options["llm_model"],
                int(options["llm_analysis"]),
                json.dumps(options, ensure_ascii=False),
                utc_now(),
                analysis_id,
            ),
        )

    started = time.perf_counter()
    pair_stack_service_url = ""
    pair_stack_service_error = ""
    try:
        pair_stack_service_url = ensure_pair_stack_service()
    except Exception as exc:
        pair_stack_service_error = str(exc)

    cmd = analysis_command(
        proposal_txt,
        run_dir,
        out_json,
        out_md,
        proposal_json=proposal_json,
        generate=options["assertion_mode"] == "api_assertions",
        document_type=options["document_type"],
        assertion_mode=options["assertion_mode"],
        pair_stack_service_url=pair_stack_service_url,
    )
    try:
        proc = subprocess.run(cmd, cwd=Path(__file__).parent, text=True, capture_output=True, timeout=900)
        elapsed = round(time.perf_counter() - started, 2)
        if proc.returncode != 0:
            raise RuntimeError((proc.stderr or proc.stdout or "Analiza nije uspela.").strip())
        verifier_stdout = ""
        if llm_analysis:
            with db_connect() as con:
                con.execute(
                    "UPDATE analyses SET status = 'running_llm', error = '', updated_at = ? WHERE id = ?",
                    (utc_now(), analysis_id),
                )
            verifier_json = run_dir / "proposal.llm_verifier.json"
            verifier_md = run_dir / "proposal.llm_verifier.md"
            verifier_cmd = [
                sys.executable,
                str(Path(__file__).with_name("llm_verifier.py")),
                "--from-final-report",
                str(out_json),
                "--execute",
                "--max-tasks",
                "0",
                "--db",
                str(ASSERTION_DB),
                "--env-file",
                str(Path(__file__).with_name(".env")),
                "--out-json",
                str(verifier_json),
                "--out-md",
                str(verifier_md),
            ]
            verifier_proc = subprocess.run(
                verifier_cmd,
                cwd=Path(__file__).parent,
                text=True,
                capture_output=True,
                timeout=1200,
            )
            if verifier_proc.returncode != 0:
                raise RuntimeError((verifier_proc.stderr or verifier_proc.stdout or "LLM analiza nije uspela.").strip())
            verifier_stdout = verifier_proc.stdout[-4000:]
            rerun_cmd = analysis_command(
                proposal_txt,
                run_dir,
                out_json,
                out_md,
                proposal_json=proposal_json,
                verifier_json=verifier_json,
                generate=False,
                document_type=options["document_type"],
                assertion_mode=options["assertion_mode"],
                pair_stack_service_url=pair_stack_service_url,
            )
            rerun_proc = subprocess.run(
                rerun_cmd,
                cwd=Path(__file__).parent,
                text=True,
                capture_output=True,
                timeout=900,
            )
            if rerun_proc.returncode != 0:
                raise RuntimeError((rerun_proc.stderr or rerun_proc.stdout or "Analiza sa LLM rezultatima nije uspela.").strip())
            proc = rerun_proc
            elapsed = round(time.perf_counter() - started, 2)
        report = json.loads(out_json.read_text(encoding="utf-8"))
        report["ui_options"] = options
        report["pair_stack_service"] = {
            "url": pair_stack_service_url,
            "error": pair_stack_service_error,
            "enabled": bool(pair_stack_service_url),
        }
        report["ui_normalized"] = normalize_report(report)
        md = out_md.read_text(encoding="utf-8") if out_md.exists() else ""
        with db_connect() as con:
            con.execute(
                """
                UPDATE analyses
                SET status = 'done', error = '', report_json = ?, report_md = ?,
                    algorithm_version = ?, prompt_version = ?, llm_model = ?, llm_enabled = ?,
                    analysis_options_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(report, ensure_ascii=False),
                    md,
                    options["algorithm_version"],
                    options["prompt_version"],
                    options["llm_model"],
                    int(options["llm_analysis"]),
                    json.dumps(options, ensure_ascii=False),
                    utc_now(),
                    analysis_id,
                ),
            )
            result = load_analysis(con, analysis_id)
            result["last_run_seconds"] = elapsed
            service_stdout = f"pair_stack_service_error: {pair_stack_service_error}\n" if pair_stack_service_error else ""
            result["stdout"] = service_stdout + ((verifier_stdout + "\n") if verifier_stdout else "") + proc.stdout[-4000:]
            return result
    except Exception as exc:
        with db_connect() as con:
            con.execute(
                "UPDATE analyses SET status = 'error', error = ?, updated_at = ? WHERE id = ?",
                (str(exc), utc_now(), analysis_id),
            )
            return load_analysis(con, analysis_id)


def save_feedback(analysis_id: str, finding_id: str, kind: str, verdict: str, note: str) -> dict[str, Any]:
    now = utc_now()
    with db_connect() as con:
        if not con.execute("SELECT 1 FROM analyses WHERE id = ?", (analysis_id,)).fetchone():
            raise KeyError(analysis_id)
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


def read_create_payload(handler: BaseHTTPRequestHandler) -> tuple[str, str, str, str, str, str, list[str]]:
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
        if "file" in files:
            filename, data = files["file"]
            text, warnings = extract_upload_text(filename, data)
        return title, description, filename, text, document_type, assertion_mode, warnings
    payload = read_json_body(handler)
    return (
        str(payload.get("title") or ""),
        str(payload.get("description") or ""),
        str(payload.get("filename") or ""),
        str(payload.get("text") or ""),
        normalize_document_type(payload.get("document_type")),
        normalize_assertion_mode(payload.get("assertion_mode")),
        [],
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "AssertionGenUI/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[ui] {self.address_string()} {fmt % args}", flush=True)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/":
                text_response(self, HTML)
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
            match = re.match(r"^/api/analyses/([0-9a-f]{12})$", parsed.path)
            if match:
                with db_connect() as con:
                    json_response(self, load_analysis(con, match.group(1)))
                return
            text_response(self, "Not found", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
        except KeyError:
            json_response(self, {"error": "Analiza nije pronađena."}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            json_response(self, {"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/analyses":
                title, description, filename, text, document_type, assertion_mode, warnings = read_create_payload(self)
                if not text.strip():
                    json_response(self, {"error": "Nema teksta za analizu."}, HTTPStatus.BAD_REQUEST)
                    return
                json_response(
                    self,
                    create_analysis(title, description, filename, text, document_type, assertion_mode, warnings),
                    HTTPStatus.CREATED,
                )
                return
            match = re.match(r"^/api/analyses/([0-9a-f]{12})/analyze$", parsed.path)
            if match:
                payload = read_json_body(self)
                json_response(
                    self,
                    run_analysis(
                        match.group(1),
                        bool(payload.get("llm_analysis")),
                        normalize_document_type(payload.get("document_type")),
                        normalize_assertion_mode(payload.get("assertion_mode")),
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
            json_response(self, {"error": "Analiza nije pronađena."}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            json_response(self, {"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)


HTML = r"""<!doctype html>
<html lang="sr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Analiza predloga propisa</title>
  <style>
    :root{--ink:#1f2933;--muted:#64707d;--line:#d7dee8;--panel:#ffffff;--panel-soft:#f7f9fc;--page:#eef2f6;--blue:#155eef;--blue-deep:#0f2f5f;--green:#18794e;--red:#c81e1e;--red-soft:#fff1f1;--yellow:#b7791f;--yellow-soft:#fff8df;--shadow:0 18px 42px rgba(25,36,54,.08)}
    *{box-sizing:border-box} body{margin:0;font:14px/1.5 "Segoe UI",Arial,sans-serif;color:var(--ink);background:var(--page)}
    header{height:64px;background:#111827;color:#fff;border-bottom:1px solid #0b111c;display:flex;align-items:center;justify-content:space-between;padding:0 22px;position:sticky;top:0;z-index:3;box-shadow:0 6px 22px rgba(0,0,0,.14)}
    h1{font-size:18px;margin:0;font-weight:800} h1:after{content:"private MVP";margin-left:10px;font-size:11px;font-weight:800;text-transform:uppercase;color:#b8c7dc;background:#243244;border:1px solid #34455c;border-radius:999px;padding:3px 8px}
    .status{font-weight:800;padding:5px 10px;border-radius:999px;background:#263447;color:#dbe6f3}.status.done{background:#123f2a;color:#c7f6d9}.status.error{background:#5b1518;color:#ffd4d4}.status.running,.status.running_llm{background:#563b06;color:#ffe3a3}
    main{display:grid;grid-template-columns:minmax(420px,46vw) 1fr;gap:18px;padding:18px;min-height:calc(100vh - 64px)}
    section{background:var(--panel);border:1px solid var(--line);border-radius:8px;min-width:0;box-shadow:var(--shadow)}.pane{display:flex;flex-direction:column;min-height:calc(100vh - 100px);overflow:hidden}
    .tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:12px;border-bottom:1px solid var(--line);background:var(--panel-soft)}.tools input[type=text]{flex:1;min-width:190px}
    .check{display:inline-flex;align-items:center;gap:6px;font-weight:800;color:#344255;background:#eef3f8;border:1px solid var(--line);border-radius:6px;padding:6px 8px}
    .descrow{display:flex;gap:8px;padding:10px 12px;border-bottom:1px solid var(--line);background:#fbfcfe}.descrow textarea{min-height:54px}
    button{border:1px solid #aeb8c5;background:#fff;border-radius:6px;padding:7px 11px;font-weight:800;cursor:pointer;color:#263241;transition:background .12s ease,border-color .12s ease,transform .12s ease}button:hover{background:#f3f6fa;border-color:#8d99a8}button:active{transform:translateY(1px)}button.primary{background:var(--blue);border-color:var(--blue);color:#fff}button.primary:hover{background:#0f4fd0}button.danger{background:var(--red);border-color:var(--red);color:#fff}button.good{background:var(--green);border-color:var(--green);color:#fff}button.warn{background:var(--yellow);border-color:var(--yellow);color:#fff}
    input,textarea,select{font:inherit;border:1px solid #cfd8e3;border-radius:6px;padding:7px;background:#fff;color:var(--ink)}input:focus,textarea:focus,select:focus{outline:2px solid rgba(21,94,239,.18);border-color:#7aa2f7}textarea{width:100%;resize:vertical}
    #editor{flex:1;min-height:540px;border:0;border-radius:0;padding:16px 18px;font-family:"Segoe UI",Arial,sans-serif;line-height:1.58;white-space:pre-wrap;background:#fff}
    .tabs{display:flex;gap:7px;padding:11px;border-bottom:1px solid var(--line);background:var(--panel-soft)}.tab.active{background:#1f2937;color:#fff;border-color:#1f2937}
    .results{padding:12px;overflow:auto}.finding{border:1px solid var(--line);border-radius:8px;margin-bottom:12px;overflow:hidden;background:#fff;box-shadow:0 8px 20px rgba(25,36,54,.05)}.finding.red{border-left:6px solid var(--red);background:linear-gradient(90deg,var(--red-soft),#fff 18%)}.finding.yellow{border-left:6px solid var(--yellow);background:linear-gradient(90deg,var(--yellow-soft),#fff 18%)}
    .fh{display:flex;gap:7px;align-items:center;flex-wrap:wrap;padding:10px 12px;background:rgba(247,249,252,.86);border-bottom:1px solid var(--line)}.fid{font-weight:900;color:#111827}.badge{font-size:12px;background:#e9eef5;color:#334155;border:1px solid #d5deea;border-radius:5px;padding:2px 7px}.spacer{margin-left:auto}
    details{padding:11px 12px}summary{font-weight:800;cursor:pointer}.quotegrid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0}.quote{border:1px solid var(--line);border-radius:7px;min-width:0;background:#fff}.ql{font-weight:900;font-size:11px;text-transform:uppercase;background:#eef3f8;border-bottom:1px solid var(--line);padding:6px 8px;color:#465569}.qt{padding:9px;white-space:pre-wrap;max-height:250px;overflow:auto}.hl{background:#fff176;border-radius:3px;padding:0 1px;box-shadow:0 0 0 1px rgba(183,121,31,.12)}
    .diff{display:grid;grid-template-columns:140px 1fr 1fr;gap:7px;margin:7px 0;font-size:12px}.diff div{background:#f3f6fa;padding:7px;border-radius:6px;word-break:break-word;border:1px solid #e1e7ef}.reason{background:#fff8df;border:1px solid #e8c35b;border-radius:7px;padding:8px 9px;margin:9px 0}.feedback{display:flex;gap:7px;flex-wrap:wrap;margin-top:9px}.feedback textarea{min-height:36px;flex:1;min-width:240px}
    .history{max-height:180px;overflow:auto;border-top:1px solid var(--line);background:#fbfcfe}.history button{display:block;width:100%;border:0;border-bottom:1px solid #e8edf4;border-radius:0;text-align:left;background:#fbfcfe;padding:9px 12px}.history button:hover{background:#f0f4f8}.meta{font-size:12px;color:var(--muted);padding:8px 10px}.empty{padding:28px;color:var(--muted);text-align:center}
    .quality{border-bottom:1px solid var(--line);background:#fff;padding:10px 12px}.qualitybar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.metric{font-size:12px;border:1px solid var(--line);border-radius:6px;padding:4px 7px;background:#f3f6fa}.policylist{display:grid;gap:5px;margin-top:8px;font-size:12px}.policyrow{display:grid;grid-template-columns:minmax(140px,1fr) 72px 82px 1fr;gap:7px;align-items:center}.policyrow span{background:#f3f6fa;border:1px solid #e1e7ef;border-radius:5px;padding:5px 7px;min-width:0;overflow:hidden;text-overflow:ellipsis}
    @media(max-width:980px){header{height:auto;min-height:62px;gap:10px;align-items:flex-start;flex-direction:column;padding:12px 14px}main{grid-template-columns:1fr;padding:12px}.pane{min-height:auto}#editor{min-height:380px}.quotegrid,.diff{grid-template-columns:1fr}.policyrow{grid-template-columns:1fr 72px 82px}}
  </style>
</head>
<body>
  <header>
    <h1>Analiza predloga propisa</h1>
    <div><span id="analysisId"></span> <span id="status" class="status">Nije pokrenuto</span></div>
  </header>
  <main>
    <section class="pane">
      <div class="tools">
        <input id="title" type="text" placeholder="Naziv analize">
        <select id="documentType" title="Tip ulaznog dokumenta">
          <option value="proposal" selected>Predlog propisa</option>
          <option value="consolidated_test">Važeći/prečišćen akt za test</option>
        </select>
        <select id="assertionMode" title="Nacin assertivizacije">
          <option value="local_article_fallback" selected>Brzi parser</option>
          <option value="api_assertions">API parser</option>
        </select>
        <input id="file" type="file" accept=".txt,.docx,.pdf">
        <button id="createBtn">Pripremi</button>
        <button id="saveTextBtn">Sačuvaj tekst</button>
        <label class="check"><input id="llmAnalysis" type="checkbox"> LLM analiza kandidata</label>
        <button id="analyzeBtn" class="primary">Pokreni analizu</button>
      </div>
      <div class="descrow">
        <textarea id="description" placeholder="Opis analize (opciono)"></textarea>
      </div>
      <textarea id="editor" placeholder="Nalepi tekst predloga propisa ili učitaj fajl..."></textarea>
      <div class="meta" id="prepMeta"></div>
      <div class="history" id="history"></div>
    </section>
    <section class="pane">
      <div class="quality">
        <div class="qualitybar">
          <button id="qualityBtn">Osveži kvalitet</button>
          <span id="qualitySummary" class="meta">Feedback nije učitan.</span>
        </div>
        <div id="qualityDetails" class="policylist"></div>
      </div>
      <div class="tabs">
        <button class="tab active" data-tab="conflicts">Konflikti</button>
        <button class="tab" data-tab="candidates">Kandidati</button>
        <button class="tab" data-tab="formal">Formalno</button>
      </div>
      <div class="results" id="results"><div class="empty">Rezultati će se prikazati ovde.</div></div>
    </section>
  </main>
  <script>
    let current=null, tab="conflicts", dashboard=null;
    const $=id=>document.getElementById(id);
    const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
    const normToken=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/đ/g,"dj").replace(/[^0-9a-z%]+/g," ").trim();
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
      return `${value} dana`;
    }
    function highlightText(text, ownDiff, otherDiff, phrases=[]){
      if((phrases||[]).length) return highlightPhrases(text, phrases);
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
      if(deadline) return {proposal:[deadlinePhrase(deadline.proposal)], existing:[deadlinePhrase(deadline.existing)]};
      return {proposal:[], existing:[]};
    }
    function sourceDiff(it){
      const d=(it.slot_diffs||[]).find(x=>x.slot==="deadline_text") || (it.slot_diffs||[]).find(x=>x.slot==="time") || (it.slot_diffs||[]).find(x=>x.slot==="source_text") || (it.slot_diffs||[]).find(x=>x.slot==="object.normalized") || null;
      return d || {};
    }
    async function api(url, opts={}) {
      const r=await fetch(url, opts); const d=await r.json().catch(()=>({error:"Nevažeći odgovor servera"}));
      if(!r.ok) throw new Error(d.error||r.statusText); return d;
    }
    function setStatus(s, err=""){const el=$("status"); el.textContent=err||s; el.className="status "+(s||"").toLowerCase();}
    function normalized(){return current?.report?.ui_normalized || {conflicts:[],candidates:[],formal:[]};}
    function feedbackFor(id){return current?.feedback?.[id] || null;}
    function pctText(v){return v===null||v===undefined?"n/a":`${v}%`;}
    function documentType(){return $("documentType")?.value || "proposal";}
    function assertionMode(){return $("assertionMode")?.value || "local_article_fallback";}
    function renderDashboard(){
      const summary=dashboard?.summary||{};
      const byBucket=summary.by_bucket||{};
      const overall=summary.overall||{};
      const q=$("qualitySummary"), d=$("qualityDetails");
      if(!dashboard || !summary.feedback_total){q.textContent="Nema feedbacka."; d.innerHTML=""; return;}
      const red=byBucket.conflicts||{}, yellow=byBucket.candidates||{}, formal=byBucket.formal||{};
      q.innerHTML=`Feedback ${esc(summary.feedback_total)} · snapshot ${esc(summary.feedback_with_snapshot||0)} · pair ${esc(summary.feedback_with_pair_model||0)} · ukupno ${esc(pctText(overall.positive_rate_percent))} · crveno ${esc(pctText(red.positive_rate_percent))} · žuto ${esc(pctText(yellow.positive_rate_percent))} · formalno ${esc(pctText(formal.positive_rate_percent))}`;
      const candidateRows=(dashboard.candidate_policy||[]).slice(0,5);
      const pairRows=(dashboard.pair_model_policy||[]).slice(0,7);
      const renderRows=(title,rows,key)=>
        rows.length?`<div class="meta">${esc(title)}</div>`+rows.map(r=>`<div class="policyrow"><span title="${esc(r[key])}">${esc(r[key])}</span><span>${esc(r.confirmed)}/${esc(r.decided)}</span><span>${esc(pctText(r.positive_rate_percent))}</span><span>${esc(r.recommendation)}</span></div>`).join(""):"";
      d.innerHTML=[
        renderRows("Kandidati po rule/type",candidateRows,"rule_or_type"),
        renderRows("Pair model score opsezi",pairRows,"score_range")
      ].filter(Boolean).join("");
    }
    async function loadDashboard(){dashboard=await api("/api/feedback-dashboard").catch(()=>null); renderDashboard();}
    function render(){
      $("analysisId").textContent=current?`ID ${current.id}`:""; setStatus(current?.status||"Nije pokrenuto", current?.error||"");
      if(current){$("title").value=current.title||""; $("description").value=current.description||""; $("editor").value=current.cleaned_text||""; const p=current.preprocessing||{};
        $("documentType").value=current.analysis_options?.document_type||"proposal";
        $("assertionMode").value=current.analysis_options?.assertion_mode||"local_article_fallback";
        $("prepMeta").textContent=`Članova: ${p.article_count||0}; karaktera: ${p.cleaned_length||0}`+(p.transliterated?"; latinizovano":"")+(p.warnings?.length?`; upozorenja: ${p.warnings.join(" | ")}`:"");
      }
      renderResults(); loadHistory();
    }
    function renderResults(){
      const items=normalized()[tab]||[]; const root=$("results");
      if(!items.length){root.innerHTML='<div class="empty">Nema nalaza za ovaj tab.</div>'; return;}
      root.innerHTML=items.map((it,i)=>findingHtml(it,i)).join("");
    }
    function findingHtml(it,i){
      const fb=feedbackFor(it.id); const diffs=(it.slot_diffs||[]).map(d=>`<div class="diff"><div><b>${esc(d.slot_label||d.slot)}</b>${d.reason?`<br><span class="meta">${esc(d.reason)}</span>`:""}</div><div>${esc(d.proposal)}</div><div>${esc(d.existing)}</div></div>`).join("");
      const sd=sourceDiff(it);
      const hints=highlightHints(it);
      const proposalHtml=highlightText(it.proposal_quote||"", sd.proposal||it.proposal_quote||"", sd.existing||it.existing_quote||"", hints.proposal);
      const existingHtml=highlightText(it.existing_quote||"", sd.existing||it.existing_quote||"", sd.proposal||it.proposal_quote||"", hints.existing);
      const alts=(it.alternatives||[]).length?`<div class="meta">Sakriveno sličnih/duplih nalaza: ${it.alternative_count}. ${it.alternatives.map(a=>`${esc(a.existing_doc_id)} čl. ${esc(a.existing_article)} r${esc(a.rank)}`).join("; ")}</div>`:"";
      const alg=it.algorithm_assessment||{}, llm=it.llm_assessment||{}, pm=it.pair_model_assessment||{};
      const pmThresholds=pm.thresholds||{};
      const pmScores=pm.score_kind==="stack"?`stack ${esc(pm.stack_score??pm.score)} / TF-IDF ${esc(pm.tfidf_score??"-")} / BERT ${esc(pm.bert_score??"-")}`:`score ${esc(pm.score)}`;
      const pmLine=pm.score!=null?`<br>Pair model: ${pmScores} / ${esc(pm.bucket||"-")} / red ${esc(pmThresholds.red??"-")} / candidate ${esc(pmThresholds.candidate??"-")}${pm.pre_pair_model_status?`<br>Promovisano iz: ${esc(pm.pre_pair_model_status)} / ${esc(pm.pre_pair_model_source||"-")}`:""}`:(pm.error?`<br>Pair model: ${esc(pm.error)}`:"");
      const assessments=`<div class="meta">Algoritam: ${esc(alg.final_status_label||alg.final_status||it.status_label||it.status||"-")} / ${esc(alg.final_source_label||alg.final_source||"-")} / ${esc(alg.conflict_type_label||alg.conflict_type||it.type_label||it.type||"-")}${alg.confidence!=null?` / conf ${esc(alg.confidence)}`:""}${pmLine}<br>LLM: ${esc(llm.verdict_label||llm.verdict||"nije pokrenut")}${llm.confidence!=null?` / conf ${esc(llm.confidence)}`:""}${llm.conflict_type?` / ${esc(llm.conflict_type_label||llm.conflict_type)}`:""}${llm.explanation?`<br>${esc(llm.explanation)}`:""}${llm.blocking_reason_if_no_conflict?`<br>Razlog za odbijanje: ${esc(llm.blocking_reason_if_no_conflict)}`:""}<br>Čovek: ${fb?esc(fb.verdict):"nije ocenjeno"}${fb?.note?` / ${esc(fb.note)}`:""}</div>`;
      return `<article class="finding ${it.severity||'yellow'}">
        <div class="fh"><span class="fid">${esc(it.id)}</span><span class="badge">Čl. ${esc(it.proposal_article||"-")}</span><span class="badge">${esc(it.type_label||it.type||"-")}</span><span class="badge">${esc(it.status_label||it.status||"-")}</span><span class="spacer"></span>${fb?`<span class="badge">${esc(fb.verdict)}</span>`:""}</div>
        <details ${i===0?"open":""}><summary>${esc(it.reason||it.rule_id||it.type||"Nalaz")}</summary>
          <div class="reason">${esc(it.reason||"")}</div>
          <div class="quotegrid"><div class="quote"><div class="ql">Predlog</div><div class="qt">${proposalHtml}</div></div><div class="quote"><div class="ql">Važeći / referenca</div><div class="qt">${existingHtml}</div></div></div>
          ${diffs}${assessments}<div class="meta">${esc(it.existing_doc_id||"")} ${esc(it.existing_article||"")} ${esc(it.source_path||"")}</div>${alts}
          <div class="feedback"><button class="good" onclick="sendFeedback('${esc(it.id)}','${esc(it.kind)}','confirmed')">Jeste</button><button class="danger" onclick="sendFeedback('${esc(it.id)}','${esc(it.kind)}','false_positive')">Nije</button><button class="warn" onclick="sendFeedback('${esc(it.id)}','${esc(it.kind)}','uncertain')">Proveriti</button><textarea id="note_${esc(it.id)}" placeholder="Komentar">${esc(fb?.note||"")}</textarea></div>
        </details></article>`;
    }
    async function createAnalysis(){
      setStatus("running");
      const fd=new FormData(); fd.append("title",$("title").value); fd.append("description",$("description").value); fd.append("document_type",documentType()); fd.append("assertion_mode",assertionMode()); fd.append("text",$("editor").value);
      if($("file").files[0]) fd.append("file",$("file").files[0]);
      try{current=await api("/api/analyses",{method:"POST",body:fd}); render();}catch(e){setStatus("error",e.message);}
    }
    async function saveText(){ try{ if(!current) return createAnalysis(); setStatus("running"); current=await api(`/api/analyses/${current.id}/text`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title:$("title").value,description:$("description").value,document_type:documentType(),assertion_mode:assertionMode(),text:$("editor").value})}); render(); }catch(e){setStatus("error",e.message);} }
    async function analyze(){ try{ if(!current) await createAnalysis(); if(!current) return; setStatus("running"); current=await api(`/api/analyses/${current.id}/analyze`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({llm_analysis:$("llmAnalysis").checked,document_type:documentType(),assertion_mode:assertionMode()})}); render(); }catch(e){setStatus("error",e.message);} }
    async function sendFeedback(id,kind,verdict){ try{ const note=$(`note_${id}`)?.value||""; current=await api(`/api/analyses/${current.id}/feedback`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({finding_id:id,kind,verdict,note})}); renderResults(); loadDashboard(); }catch(e){setStatus("error",e.message);} }
    async function loadHistory(){ const h=$("history"); const d=await api("/api/analyses").catch(()=>({analyses:[]})); h.innerHTML=d.analyses.map(a=>`<button onclick="openAnalysis('${a.id}')"><b>${esc(a.title)}</b>${a.description?`<br>${esc(a.description)}`:""}<br><span class="meta">${esc(a.status)} · ${esc(a.updated_at)}</span></button>`).join("");}
    async function openAnalysis(id){ current=await api(`/api/analyses/${id}`); render(); }
    document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{tab=b.dataset.tab; document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===b)); renderResults();});
    $("createBtn").onclick=createAnalysis; $("saveTextBtn").onclick=saveText; $("analyzeBtn").onclick=analyze; $("qualityBtn").onclick=loadDashboard; loadHistory(); loadDashboard();
  </script>
</body>
</html>
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local AssertionGen UI.")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    RUN_ROOT.mkdir(exist_ok=True)
    with db_connect():
        pass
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
