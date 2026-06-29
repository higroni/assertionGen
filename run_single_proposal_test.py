#!/usr/bin/env python3
"""Run the conflict pipeline for one real proposal document."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from conflict_decision_policy import final_accepts_verifier_conflict, route_rule_result
from evaluate_applicability import row_to_assertion
from evaluate_rule_pipeline import auto_accept_finding, get_assertion_row
from evaluate_sqlite_retrieval import connect, retrieve
from final_conflict_report import (
    compact_list,
    format_slot_diffs,
    format_source_line,
    load_verifier_cache,
    short_text,
    source_ref,
    verifier_key,
)
from generate_assertions import (
    DEFAULT_API_URL,
    DEFAULT_ENV_FILE,
    DEFAULT_MODEL,
    DEFAULT_PROMPT_FILE,
    call_openai,
    load_env_file,
    parse_model_json,
    read_text,
    write_json,
)
from llm_verifier import assertion_view
from rule_engine import analyze_pair


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_DIR = Path("proposal_test_output")
DEFAULT_LEGALFILES_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test one proposed law against the local assertion database.")
    parser.add_argument("--proposal-txt", type=Path, default=None, help="Proposal .txt file. Required when generating assertions.")
    parser.add_argument("--proposal-json", type=Path, default=None, help="Existing proposal assertions JSON. If omitted, output is derived from --proposal-txt.")
    parser.add_argument("--generate", action="store_true", help="Generate proposal assertions via OpenAI when JSON is missing or --overwrite-assertions is set.")
    parser.add_argument("--overwrite-assertions", action="store_true")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--prompt-file", type=Path, default=DEFAULT_PROMPT_FILE)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--max-output-tokens", type=int, default=32000)
    parser.add_argument("--chunk-articles", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-chunk-chars", type=int, default=7000)
    parser.add_argument("--max-chunk-articles", type=int, default=6)
    parser.add_argument("--raw-article-fallback", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=5)
    parser.add_argument("--doc-context-prior", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--doc-prior-min-source-sim", type=float, default=0.75)
    parser.add_argument("--doc-prior-min-score", type=float, default=70.0)
    parser.add_argument("--doc-prior-min-evidence", type=float, default=1.5)
    parser.add_argument("--doc-prior-weight", type=float, default=4.0)
    parser.add_argument("--doc-prior-max-boost", type=float, default=12.0)
    parser.add_argument("--provenance-gate-auto-final", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--provenance-gate-min-best-prior", type=float, default=8.0)
    parser.add_argument("--provenance-gate-prior-margin", type=float, default=2.0)
    parser.add_argument("--limit-assertions", type=int, default=None)
    parser.add_argument("--as-of-date", default="2026-06-28")
    parser.add_argument("--verifier-json", action="append", type=Path, default=[])
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    parser.add_argument("--max-md-findings", type=int, default=80)
    return parser.parse_args()


def slug(value: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z_-]+", "_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "proposal"


def default_proposal_json(args: argparse.Namespace) -> Path:
    if args.proposal_json:
        return args.proposal_json
    if not args.proposal_txt:
        raise SystemExit("Pass --proposal-json or --proposal-txt.")
    return args.out_dir / f"{slug(args.proposal_txt.stem)}.assertions.json"


def proposal_doc_id(path: Path | None) -> str:
    stem = slug(path.stem if path else "proposal")
    return f"PROPOSAL_{stem}"


def build_proposal_user_message(source_file: Path, doc_id: str, text: str, chunk_label: str = "") -> str:
    source_path = str(source_file)
    chunk_line = f"deo: {chunk_label}\n" if chunk_label else ""
    return (
        f"ULAZ (doc_id: {doc_id}):\n"
        f"source_path: {source_path}\n\n"
        f"{chunk_line}"
        f"{text}\n\n"
        "Vrati iskljucivo validan JSON niz assertion objekata za ovaj predlog propisa. "
        f"Za svaki assertion koristi doc_id tacno \"{doc_id}\" i source_path tacno \"{source_path}\"."
    )


def strip_qa_markers(text: str) -> str:
    """Remove manual QA separators before assertion generation."""
    return "\n".join(line for line in text.splitlines() if line.strip() != "=======")


ARTICLE_HEADER_RE = re.compile(r"(?im)^\s*(?:\u010clan|Clan)\s+(\d+[a-zA-Z]*)\s*\.?")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def split_article_chunks(text: str, max_chars: int, max_articles: int) -> list[str]:
    matches = list(ARTICLE_HEADER_RE.finditer(text))
    if not matches:
        return [text]

    preamble = text[: matches[0].start()].strip()
    chunks: list[str] = []
    current = preamble
    current_articles = 0
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start() : end].strip()
        if (
            current_articles > 0
            and (len(current) + len(block) > max_chars or current_articles >= max_articles)
        ):
            chunks.append(current.strip())
            current = ""
            current_articles = 0
        current = f"{current.rstrip()}\n\n{block}" if current.strip() else block
        current_articles += 1
    if current.strip():
        chunks.append(current.strip())
    return chunks or [text]


def document_context_text(text: str, max_chars: int = 2200) -> str:
    stripped = re.sub(r"\s+", " ", text).strip()
    first_article = ARTICLE_HEADER_RE.search(text)
    if first_article:
        preamble = re.sub(r"\s+", " ", text[: first_article.start()]).strip()
        if preamble:
            return preamble[:max_chars]
    return stripped[:max_chars]


def attach_document_context(assertions: list[dict[str, Any]], text: str) -> list[dict[str, Any]]:
    context = document_context_text(text)
    if not context:
        return assertions
    for assertion in assertions:
        assertion.setdefault("document_context_text", context)
    return assertions


def iter_article_sections(text: str) -> list[tuple[str, str]]:
    matches = list(ARTICLE_HEADER_RE.finditer(text))
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        article_num = match.group(1)
        article_text = re.sub(r"\s+", " ", text[match.start() : end]).strip()
        if article_text:
            sections.append((article_num, article_text))
    return sections


def compact_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def normalize_light(value: str) -> str:
    value = value.lower()
    replacements = str.maketrans({"č": "c", "ć": "c", "š": "s", "ž": "z", "đ": "d"})
    value = value.translate(replacements)
    value = re.sub(r"[^0-9a-z%]+", " ", value)
    return compact_ws(value)


def normalize_without_list_markers(value: str) -> str:
    value = re.sub(r"\b\d+\)\s*", " ", value or "")
    value = re.sub(r"\b(pocinje|počinje)\s+de\s+se\b", r"\1 da se", value, flags=re.IGNORECASE)
    return normalize_light(value)


def source_text_has_no_material_delta(left: str, right: str) -> bool:
    left_norm = normalize_without_list_markers(left)
    right_norm = normalize_without_list_markers(right)
    if not left_norm or not right_norm:
        return False
    if left_norm == right_norm:
        return True
    shorter, longer = sorted((left_norm, right_norm), key=len)
    return len(shorter) >= 120 and shorter in longer


def sentence_units(text: str) -> list[str]:
    text = compact_ws(text.replace("*", " "))
    parts = []
    for sentence in SENTENCE_SPLIT_RE.split(text):
        sentence = compact_ws(sentence)
        if len(sentence) >= 18:
            parts.append(sentence)
    return parts


def numeric_values(text: str) -> tuple[str, ...]:
    text = re.sub(r"\b\d+\)\s*", " ", text or "")
    normalized = normalize_light(text)
    values = list(re.findall(r"\b\d+(?:%)?\b", normalized))
    number_words = {
        "jedan": "1",
        "jedna": "1",
        "jedno": "1",
        "jednog": "1",
        "jednim": "1",
        "dva": "2",
        "dve": "2",
        "tri": "3",
        "cetiri": "4",
        "cetri": "4",
        "pet": "5",
        "sest": "6",
        "sedam": "7",
        "osam": "8",
        "devet": "9",
        "deset": "10",
        "jedanaest": "11",
        "dvanaest": "12",
        "trinaest": "13",
        "cetrnaest": "14",
        "petnaest": "15",
        "sesnaest": "16",
        "sedamnaest": "17",
        "osamnaest": "18",
        "devetnaest": "19",
        "dvadeset": "20",
    }
    for token in re.findall(r"\b[a-z]+\b", normalized):
        if token in number_words:
            values.append(number_words[token])
    return tuple(values)


def contains_negation(text: str) -> bool:
    return bool(re.search(r"\bne\s+(?:moze|mogu|sme|smeju|izdaje|izdaju|osniva|posluje|isplacivati)\b", normalize_light(text)))


def named_marker_changes(proposal_sentence: str, existing_sentence: str) -> list[dict[str, str]]:
    markers = [
        "savez",
        "ustav",
        "ministarstvo",
        "vlada",
        "republika moldavija",
        "republike moldavije",
        "fizicka lica",
        "pravna lica",
        "preduzetnici",
        "pre prodaje",
        "nakon prodaje",
        "portir",
        "direktor",
        "sekretarica",
        "sportsko kladenje",
        "meteoroloskom stanju",
        "vremenskim prilikama",
        "organizator putovanja",
        "vlasnik privrednog lica",
        "poverilac za zastitu informacija",
        "korisnik prirodnog lekovitog faktora",
    ]
    p_norm = normalize_light(proposal_sentence)
    e_norm = normalize_light(existing_sentence)
    diffs = []
    for marker in markers:
        if (marker in p_norm) != (marker in e_norm):
            diffs.append({"marker": marker, "proposal_has": str(marker in p_norm), "existing_has": str(marker in e_norm)})
    return diffs


CONTENT_DELTA_STOPWORDS = {
    "agencija",
    "clan",
    "clana",
    "ovog",
    "stava",
    "tacka",
    "tacke",
    "koji",
    "koja",
    "koje",
    "pravilnik",
    "pravilnika",
    "sluzbenom",
    "glasniku",
    "republike",
    "srbije",
    "radi",
    "skladu",
    "zakonom",
}


def meaningful_token_delta(proposal_sentence: str, existing_sentence: str) -> tuple[str, ...]:
    p_tokens = set(normalize_light(proposal_sentence).split())
    e_tokens = set(normalize_light(existing_sentence).split())
    delta = {
        token
        for token in (p_tokens ^ e_tokens)
        if len(token) >= 5 and token not in CONTENT_DELTA_STOPWORDS and not token.isdigit()
    }
    return tuple(sorted(delta))


def resolve_existing_source_path(source_path: str) -> Path | None:
    if not source_path:
        return None
    path = Path(source_path)
    if path.exists():
        return path
    candidate = DEFAULT_LEGALFILES_ROOT / source_path
    if candidate.exists():
        return candidate
    return None


def full_existing_article_text(candidate_row: Any) -> str:
    source_path = str(candidate_row["source_path"] or "") if "source_path" in candidate_row.keys() else ""
    article_num = str(candidate_row["article_num"] or "") if "article_num" in candidate_row.keys() else ""
    path = resolve_existing_source_path(source_path)
    if not path or not article_num:
        return ""
    try:
        text = read_text(path)
    except Exception:
        return ""
    for num, article_text in iter_article_sections(text):
        if num == article_num:
            return article_text
    return ""


def best_sentence_match(sentence: str, candidates: list[str]) -> tuple[str, float]:
    normalized = normalize_light(sentence)
    best = ""
    best_score = 0.0
    for candidate in candidates:
        score = difflib.SequenceMatcher(None, normalized, normalize_light(candidate), autojunk=False).ratio()
        if score > best_score:
            best = candidate
            best_score = score
    return best, best_score


def raw_article_sub_findings(proposal: dict[str, Any], candidate_row: Any, existing: dict[str, Any]) -> list[dict[str, Any]]:
    proposal_sentences = sentence_units(str(proposal.get("source_text") or ""))
    existing_article = (
        full_existing_article_text(candidate_row) or str(existing.get("source_text") or "")
        if proposal.get("raw_source_fallback")
        else str(existing.get("source_text") or "")
    )
    existing_sentences = sentence_units(existing_article)
    sub_findings: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for proposal_sentence in proposal_sentences:
        existing_sentence, score = best_sentence_match(proposal_sentence, existing_sentences)
        if score < 0.62:
            continue
        p_nums = numeric_values(proposal_sentence)
        e_nums = numeric_values(existing_sentence)
        has_numeric_delta = p_nums != e_nums and bool(p_nums or e_nums)
        has_negation_delta = contains_negation(proposal_sentence) != contains_negation(existing_sentence)
        marker_diffs = named_marker_changes(proposal_sentence, existing_sentence)
        token_delta = meaningful_token_delta(proposal_sentence, existing_sentence)
        has_meaningful_text_delta = score >= 0.72 and len(token_delta) >= 1
        if not (has_numeric_delta or has_negation_delta or marker_diffs or has_meaningful_text_delta):
            continue
        key = (normalize_light(proposal_sentence), normalize_light(existing_sentence))
        if key in seen:
            continue
        seen.add(key)
        reasons = []
        if has_numeric_delta:
            reasons.append("numeric_delta")
        if has_negation_delta:
            reasons.append("negation_delta")
        if marker_diffs:
            reasons.append("named_marker_delta")
        if has_meaningful_text_delta:
            reasons.append("meaningful_text_delta")
        sub_findings.append(
            {
                "type": "raw_article_sentence_delta",
                "reasons": reasons,
                "similarity": round(score, 4),
                "proposal_sentence": proposal_sentence,
                "existing_sentence": existing_sentence,
                "proposal_numbers": p_nums,
                "existing_numbers": e_nums,
                "marker_diffs": marker_diffs,
                "token_delta": token_delta,
            }
        )
    article_marker_diffs = named_marker_changes(str(proposal.get("source_text") or ""), existing_article)
    existing_marker_keys = {
        tuple(sorted(str(diff.get("marker") or "") for diff in item.get("marker_diffs") or []))
        for item in sub_findings
        if item.get("marker_diffs")
    }
    marker_key = tuple(sorted(str(diff.get("marker") or "") for diff in article_marker_diffs))
    if article_marker_diffs and marker_key not in existing_marker_keys:
        sub_findings.append(
            {
                "type": "raw_article_marker_delta",
                "reasons": ["named_marker_delta"],
                "similarity": round(
                    difflib.SequenceMatcher(
                        None,
                        normalize_without_list_markers(str(proposal.get("source_text") or "")),
                        normalize_without_list_markers(existing_article),
                        autojunk=False,
                    ).ratio(),
                    4,
                ),
                "proposal_sentence": str(proposal.get("source_text") or ""),
                "existing_sentence": existing_article,
                "proposal_numbers": numeric_values(str(proposal.get("source_text") or "")),
                "existing_numbers": numeric_values(existing_article),
                "marker_diffs": article_marker_diffs,
                "token_delta": (),
            }
        )
    return sub_findings


def should_add_raw_article_fallback(article_text: str) -> bool:
    if len(article_text) >= 600:
        return True
    if bool(re.search(r"\b\d+\)\s+\S+", article_text)) and len(article_text) >= 250:
        return True
    normalized = normalize_light(article_text)
    normative_markers = (
        "moze",
        "mogu",
        "ne moze",
        "ne mogu",
        "duzan",
        "duzna",
        "mora",
        "ne sme",
        "zabran",
        "kazn",
        "rok",
        "odgovoran",
        "obezbedjuju",
        "obezbeduju",
        "obezbedjuje",
        "obezbeduje",
        "sredstva",
        "organi",
        "utvrdjuje",
        "propisuje",
        "sticanja dobiti",
        "isplatu",
    )
    return len(article_text) >= 40 and any(marker in normalized for marker in normative_markers)


def supplement_raw_article_assertions(
    assertions: list[dict[str, Any]],
    text: str,
    doc_id: str,
    source_path: str,
) -> list[dict[str, Any]]:
    existing_sources = {re.sub(r"\s+", " ", str(item.get("source_text") or "")).strip() for item in assertions}
    context = document_context_text(text)
    additions: list[dict[str, Any]] = []
    for article_num, article_text in iter_article_sections(text):
        if not should_add_raw_article_fallback(article_text):
            continue
        if any(article_text in source for source in existing_sources):
            continue
        additions.append(
            {
                "id": f"{doc_id}_raw_article_{article_num}",
                "doc_id": doc_id,
                "source_path": source_path,
                "document_context_text": context,
                "source_text": article_text,
                "article_num": article_num,
                "raw_source_fallback": True,
                "subject": {"text": f"Član {article_num}", "normalized": f"član {article_num}"},
                "action": {"action_type": "obligation", "modality": "unspecified"},
                "object": {"text": article_text, "normalized": article_text},
                "conditions": [],
                "exceptions": [],
                "scope": {},
                "norm_polarity": "obligation",
                "hierarchy_level": "bylaw",
                "temporal": {},
                "sanction": {},
                "validity": {},
            }
        )
    if additions:
        assertions = assertions + additions
    return ensure_unique_assertion_ids(assertions, doc_id)


def generate_proposal_assertions(args: argparse.Namespace, target_json: Path) -> list[dict[str, Any]]:
    if not args.proposal_txt:
        raise SystemExit("--proposal-txt is required for --generate.")
    if not args.prompt_file.exists():
        raise SystemExit(f"Prompt file does not exist: {args.prompt_file}")
    if not args.proposal_txt.exists():
        raise SystemExit(f"Proposal text file does not exist: {args.proposal_txt}")
    if not args.api_key:
        raise SystemExit("Set OPENAI_API_KEY in .env or pass --api-key.")

    prompt = read_text(args.prompt_file)
    text = strip_qa_markers(read_text(args.proposal_txt))
    doc_id = proposal_doc_id(args.proposal_txt)
    chunks = split_article_chunks(text, args.max_chunk_chars, args.max_chunk_articles) if args.chunk_articles else [text]

    last_error: BaseException | None = None
    assertions: list[dict[str, Any]] = []
    for chunk_index, chunk in enumerate(chunks, 1):
        chunk_label = f"{chunk_index}/{len(chunks)}" if len(chunks) > 1 else ""
        user_message = build_proposal_user_message(args.proposal_txt, doc_id, chunk, chunk_label)
        for attempt in range(1, args.max_retries + 1):
            try:
                raw = call_openai(
                    api_key=args.api_key,
                    api_url=args.api_url,
                    model=args.model,
                    prompt=prompt,
                    user_message=user_message,
                    timeout=args.timeout,
                    max_output_tokens=args.max_output_tokens,
                )
                parsed = parse_model_json(raw)
                assertions.extend(
                    normalize_assertion_root(parsed, fallback_doc_id=doc_id, source_path=str(args.proposal_txt))
                )
                if len(chunks) > 1:
                    print(f"Generated chunk {chunk_index}/{len(chunks)} assertions={len(assertions)}")
                break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
                last_error = exc
                print(f"Chunk {chunk_index}/{len(chunks)} attempt {attempt}/{args.max_retries} failed: {exc}", file=sys.stderr)
                if attempt < args.max_retries:
                    time.sleep(min(60, 2**attempt))
        else:
            raise RuntimeError(f"Failed chunk {chunk_index}/{len(chunks)} after {args.max_retries} attempts: {last_error}") from last_error

    assertions = ensure_unique_assertion_ids(assertions, doc_id)
    write_json(target_json, assertions)
    return assertions


def normalize_assertion_root(value: Any, *, fallback_doc_id: str, source_path: str) -> list[dict[str, Any]]:
    if isinstance(value, dict) and isinstance(value.get("assertions"), list):
        value = value["assertions"]
    if not isinstance(value, list):
        raise ValueError("Proposal assertion JSON must be a list or an object with an 'assertions' list.")

    assertions: list[dict[str, Any]] = []
    for idx, item in enumerate(value, 1):
        if not isinstance(item, dict):
            continue
        assertion = dict(item)
        assertion["doc_id"] = fallback_doc_id
        assertion.setdefault("source_path", source_path)
        assertion.setdefault("id", f"{assertion['doc_id']}_{idx:04d}")
        assertions.append(assertion)
    return assertions


def ensure_unique_assertion_ids(assertions: list[dict[str, Any]], doc_id: str) -> list[dict[str, Any]]:
    seen: dict[str, int] = {}
    for idx, assertion in enumerate(assertions, 1):
        raw_id = str(assertion.get("id") or "").strip()
        if not raw_id or not raw_id.startswith(doc_id):
            raw_id = f"{doc_id}_{idx:04d}"
        count = seen.get(raw_id, 0)
        seen[raw_id] = count + 1
        assertion["id"] = raw_id if count == 0 else f"{raw_id}_dup{count + 1:02d}"
        assertion["doc_id"] = doc_id
    return assertions


def retrieval_float(candidate: dict[str, Any], key: str) -> float:
    try:
        return float(candidate.get(key) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def local_token_overlap_ratio(left: str, right: str) -> float:
    left_tokens = {token for token in normalize_light(left).split() if len(token) > 2}
    right_tokens = {token for token in normalize_light(right).split() if len(token) > 2}
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / max(1, min(len(left_tokens), len(right_tokens)))


def normalized_subject_text(assertion: dict[str, Any]) -> str:
    subject = assertion.get("subject") or {}
    return normalize_light(str(subject.get("normalized") or subject.get("text") or ""))


def subject_is_parser_narrowing(proposal: dict[str, Any], existing: dict[str, Any]) -> bool:
    proposal_subject = normalized_subject_text(proposal)
    existing_subject = normalized_subject_text(existing)
    if not proposal_subject or not existing_subject or proposal_subject == existing_subject:
        return False
    return proposal_subject in existing_subject or existing_subject in proposal_subject


def subject_is_materially_different(proposal: dict[str, Any], existing: dict[str, Any]) -> bool:
    proposal_subject = normalized_subject_text(proposal)
    existing_subject = normalized_subject_text(existing)
    if not proposal_subject or not existing_subject:
        return False
    if subject_is_parser_narrowing(proposal, existing):
        return False
    return local_token_overlap_ratio(proposal_subject, existing_subject) < 0.45


def proposal_article_number(proposal: dict[str, Any]) -> str:
    return str(proposal.get("article_num") or proposal.get("article") or "").strip()


def candidate_article_number(candidate: dict[str, Any]) -> str:
    return str(candidate.get("article_num") or candidate.get("source_article") or "").strip()


def is_commencement_article_text(text: str) -> bool:
    normalized = normalize_light(text)
    return "stupa na snagu" in normalized or "stupaju na snagu" in normalized


def proposal_is_prefix_of_existing(proposal_text: str, existing_text: str) -> bool:
    proposal_norm = normalize_light(proposal_text)
    existing_norm = normalize_light(existing_text)
    return len(proposal_norm) >= 120 and len(existing_norm) > len(proposal_norm) + 40 and existing_norm.startswith(proposal_norm)


def build_doc_context_priors(
    con: Any,
    assertions: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, float]:
    if not args.doc_context_prior:
        return {}
    evidence: Counter[str] = Counter()
    for proposal in assertions:
        candidates = retrieve(con, proposal, min(max(args.top_k, 5), 10))
        if not candidates:
            continue
        best = candidates[0]
        source_sim = retrieval_float(best, "source_similarity_score")
        score = retrieval_float(best, "score")
        doc_id = str(best.get("doc_id") or "")
        if doc_id and source_sim >= args.doc_prior_min_source_sim and score >= args.doc_prior_min_score:
            evidence[doc_id] += source_sim
    return {
        doc_id: round(min(args.doc_prior_max_boost, value * args.doc_prior_weight), 3)
        for doc_id, value in evidence.items()
        if value >= args.doc_prior_min_evidence
    }


def apply_doc_context_priors(candidates: list[dict[str, Any]], doc_priors: dict[str, float]) -> list[dict[str, Any]]:
    if not doc_priors:
        return candidates
    adjusted = []
    for candidate in candidates:
        item = dict(candidate)
        prior = float(doc_priors.get(str(item.get("doc_id") or ""), 0.0))
        item["doc_prior_score"] = round(prior, 3)
        item["score"] = round(retrieval_float(item, "score") + prior, 6)
        adjusted.append(item)
    adjusted.sort(
        key=lambda item: (
            retrieval_float(item, "score"),
            retrieval_float(item, "location_score"),
            retrieval_float(item, "source_similarity_score"),
            retrieval_float(item, "metadata_score"),
        ),
        reverse=True,
    )
    return adjusted


class DictRow(dict):
    def keys(self) -> Any:
        return super().keys()


SOURCE_ARTICLE_CACHE: dict[str, tuple[str, list[tuple[str, str]]]] = {}


def dominant_doc_ids(doc_priors: dict[str, float], *, min_prior: float = 10.0) -> list[str]:
    return [
        doc_id
        for doc_id, score in sorted(doc_priors.items(), key=lambda item: item[1], reverse=True)
        if score >= min_prior
    ][:2]


def source_path_for_doc(con: Any, doc_id: str) -> str:
    row = con.execute(
        "SELECT source_path FROM assertions WHERE doc_id=? AND source_path<>'' LIMIT 1",
        (doc_id,),
    ).fetchone()
    return str(row["source_path"] or "") if row else ""


def source_articles_for_doc(con: Any, doc_id: str) -> tuple[str, list[tuple[str, str]]]:
    cached = SOURCE_ARTICLE_CACHE.get(doc_id)
    if cached is not None:
        return cached
    source_path = source_path_for_doc(con, doc_id)
    path = resolve_existing_source_path(source_path)
    if not path:
        SOURCE_ARTICLE_CACHE[doc_id] = ("", [])
        return SOURCE_ARTICLE_CACHE[doc_id]
    try:
        source_text = read_text(path)
    except Exception:
        SOURCE_ARTICLE_CACHE[doc_id] = ("", [])
        return SOURCE_ARTICLE_CACHE[doc_id]
    SOURCE_ARTICLE_CACHE[doc_id] = (source_path, iter_article_sections(source_text))
    return SOURCE_ARTICLE_CACHE[doc_id]


def quick_token_score(left: str, right: str) -> float:
    left_tokens = {
        token
        for token in normalize_without_list_markers(left).split()
        if len(token) >= 4 and token not in CONTENT_DELTA_STOPWORDS
    }
    right_tokens = {
        token
        for token in normalize_without_list_markers(right).split()
        if len(token) >= 4 and token not in CONTENT_DELTA_STOPWORDS
    }
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def source_article_fallback_candidates(
    con: Any,
    proposal: dict[str, Any],
    existing_candidates: list[dict[str, Any]],
    doc_priors: dict[str, float],
) -> list[tuple[dict[str, Any], dict[str, Any], DictRow]]:
    """Compare proposal text to articles in the dominant source act when assertion coverage is sparse.

    This is intentionally limited to strong document-context matches. It does not use the proposal file
    name, and it does not assume proposal article numbers are generally meaningful for new laws.
    """
    proposal_text = str(proposal.get("source_text") or "")
    if len(proposal_text) < 35:
        return []
    existing_pairs = {
        (str(item.get("doc_id") or ""), str(item.get("article_num") or ""))
        for item in existing_candidates
    }
    out: list[tuple[dict[str, Any], dict[str, Any], DictRow]] = []
    for doc_id in dominant_doc_ids(doc_priors):
        source_path, articles = source_articles_for_doc(con, doc_id)
        if not source_path or not articles:
            continue
        best_article = ""
        best_text = ""
        best_score = 0.0
        quick_candidates: list[tuple[float, str, str]] = []
        proposal_article = str(proposal.get("article_num") or "")
        for article_num, article_text in articles:
            if (doc_id, article_num) in existing_pairs:
                continue
            q_score = quick_token_score(proposal_text, article_text)
            if proposal_article and proposal_article == article_num:
                q_score += 0.25
            if q_score >= 0.08:
                quick_candidates.append((q_score, article_num, article_text))
        quick_candidates.sort(reverse=True, key=lambda item: item[0])
        for _, article_num, article_text in quick_candidates[:5]:
            score = difflib.SequenceMatcher(
                None,
                normalize_without_list_markers(proposal_text),
                normalize_without_list_markers(article_text),
                autojunk=False,
            ).ratio()
            if score > best_score:
                best_article = article_num
                best_text = article_text
                best_score = score
        if not best_article or best_score < 0.58:
            continue
        uid = f"source_article::{doc_id}::{best_article}"
        candidate = {
            "assertion_uid": uid,
            "assertion_id": f"{doc_id}_article_{best_article}_source_fallback",
            "doc_id": doc_id,
            "score": round((best_score * 100.0) + float(doc_priors.get(doc_id, 0.0)), 6),
            "text_score": 0.0,
            "metadata_score": 0.0,
            "context_score": 16.0,
            "doc_prior_score": round(float(doc_priors.get(doc_id, 0.0)), 3),
            "source_similarity_score": round(best_score, 4),
            "numeric_overlap_score": 0.0,
            "location_score": 0.0,
            "article_num": best_article,
            "paragraph_num": "",
            "item_num": "",
            "source_article_fallback": True,
        }
        existing = {
            "id": candidate["assertion_id"],
            "doc_id": doc_id,
            "source_text": best_text,
            "subject": {"text": f"Član {best_article}", "normalized": f"član {best_article}"},
            "action": {"action_type": (proposal.get("action") or {}).get("action_type", "obligation"), "modality": "unspecified"},
            "object": {"text": best_text, "normalized": best_text},
            "conditions": [],
            "exceptions": [],
            "scope": {},
            "norm_polarity": proposal.get("norm_polarity") or "obligation",
            "hierarchy_level": proposal.get("hierarchy_level") or "bylaw",
            "temporal": {},
            "sanction": {},
            "validity": {},
            "document_metadata": {"status": "active", "valid_to": None},
        }
        row = DictRow(
            {
                "assertion_uid": uid,
                "assertion_id": candidate["assertion_id"],
                "doc_id": doc_id,
                "phase6_file": "",
                "source_path": source_path,
                "article_num": best_article,
                "paragraph_num": "",
                "item_num": "",
                "source_span_start": None,
                "source_span_end": None,
                "source_span_page": None,
            }
        )
        out.append((candidate, existing, row))
    return out


def adjust_auto_accept_with_retrieval(
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    existing: dict[str, Any],
    rule_result: dict[str, Any],
    rank: int,
    accepted: bool,
    reason: str,
    args: argparse.Namespace,
    doc_priors: dict[str, float],
    sub_findings: list[dict[str, Any]] | None = None,
) -> tuple[bool, str]:
    rule_id = rule_result.get("rule_id") or ""
    source_sim = retrieval_float(candidate, "source_similarity_score")
    best_doc_prior = max((float(value) for value in doc_priors.values()), default=0.0)
    candidate_doc_prior = retrieval_float(candidate, "doc_prior_score")
    context_score = retrieval_float(candidate, "context_score")
    weak_against_dominant_doc = (
        args.provenance_gate_auto_final
        and best_doc_prior >= args.provenance_gate_min_best_prior
        and candidate_doc_prior + args.provenance_gate_prior_margin < best_doc_prior
        and context_score < 16.0
    )
    raw_without_specific_sub_findings = proposal.get("raw_source_fallback") and not sub_findings
    has_numeric_sub_finding = any(
        tuple(item.get("proposal_numbers") or ()) != tuple(item.get("existing_numbers") or ())
        and bool(item.get("proposal_numbers") or item.get("existing_numbers"))
        for item in (sub_findings or [])
    )
    has_marker_sub_finding = any(item.get("marker_diffs") for item in (sub_findings or []))
    has_negation_sub_finding = any("negation_delta" in (item.get("reasons") or []) for item in (sub_findings or []))
    has_text_sub_finding = any("meaningful_text_delta" in (item.get("reasons") or []) for item in (sub_findings or []))
    has_strong_sub_finding = has_numeric_sub_finding or has_marker_sub_finding or has_negation_sub_finding
    has_sentence_sub_finding = any(item.get("type") == "raw_article_sentence_delta" for item in (sub_findings or []))
    marker_names = {
        str(diff.get("marker") or "")
        for item in (sub_findings or [])
        for diff in (item.get("marker_diffs") or [])
    }
    only_weak_institution_marker = bool(marker_names) and marker_names <= {"ministarstvo"}
    is_source_article_fallback = bool(candidate.get("source_article_fallback"))
    proposal_article = proposal_article_number(proposal)
    existing_article = candidate_article_number(candidate)
    raw_cross_article_weak_match = (
        bool(proposal.get("raw_source_fallback"))
        and rule_id == "MATERIAL_TEXT_CHANGED_001"
        and proposal_article
        and existing_article
        and proposal_article != existing_article
        and source_sim < 0.84
        and (not has_numeric_sub_finding or is_commencement_article_text(str(proposal.get("source_text") or "")))
        and not has_negation_sub_finding
    )
    if accepted and raw_without_specific_sub_findings:
        return False, "raw_article_without_specific_sub_findings"
    if raw_cross_article_weak_match:
        return False, "raw_cross_article_weak_material_match"
    if (
        rule_id == "MATERIAL_TEXT_CHANGED_001"
        and proposal_is_prefix_of_existing(
            str(proposal.get("source_text") or ""),
            str(existing.get("source_text") or ""),
        )
    ):
        return False, "prefix_omission_routed_to_formal_review"
    if rule_id == "MATERIAL_TEXT_CHANGED_001" and only_weak_institution_marker and not has_numeric_sub_finding:
        return False, "weak_institution_marker_only"
    if rule_id == "NORM_SUBJECT_CHANGED_001" and subject_is_parser_narrowing(proposal, existing):
        return False, "subject_parser_narrowing_not_material_role_change"
    if (
        rule_id == "NORM_SUBJECT_CHANGED_001"
        and source_sim >= 0.95
        and has_text_sub_finding
        and not has_strong_sub_finding
    ):
        return False, "high_similarity_text_spelling_delta_only"
    if accepted and weak_against_dominant_doc:
        return False, "weak_provenance_against_dominant_document_context"
    if (
        accepted
        and best_doc_prior >= args.provenance_gate_min_best_prior
        and candidate_doc_prior + 0.1 < best_doc_prior
        and source_sim < 0.95
    ):
        return False, "non_dominant_document_when_strong_context_prior"
    if accepted and rule_id == "SANCTION_CHANGED_001" and source_sim < 0.70:
        return False, "source_similarity_below_0.70"
    if not sub_findings and source_text_has_no_material_delta(
        str(proposal.get("source_text") or ""),
        str(existing.get("source_text") or ""),
    ):
        return False, "no_material_delta_after_list_marker_normalization"
    if raw_without_specific_sub_findings:
        return False, "raw_article_without_specific_sub_findings"
    if (
        not accepted
        and proposal.get("raw_source_fallback")
        and best_doc_prior >= args.provenance_gate_min_best_prior
        and candidate_doc_prior + 0.1 < best_doc_prior
        and not is_source_article_fallback
    ):
        return False, "raw_candidate_not_in_dominant_document_context"
    if (
        not accepted
        and sub_findings
        and not proposal.get("raw_source_fallback")
        and rank <= 3
        and candidate_doc_prior >= args.provenance_gate_min_best_prior
        and rule_id in {"MATERIAL_TEXT_CHANGED_001", "DEADLINE_CONFLICT_001", "NORM_SUBJECT_CHANGED_001"}
        and (
            (has_numeric_sub_finding and source_sim >= 0.55)
            or (has_marker_sub_finding and source_sim >= 0.90)
            or (has_negation_sub_finding and source_sim >= 0.70)
        )
    ):
        return True, "specific_sub_findings_same_document"
    if (
        is_source_article_fallback
        and rule_id == "MATERIAL_TEXT_CHANGED_001"
        and candidate_doc_prior >= args.provenance_gate_min_best_prior
        and sub_findings
        and has_strong_sub_finding
        and has_sentence_sub_finding
        and source_sim >= 0.58
    ):
        return True, "dominant_source_article_fallback"
    if (
        not accepted
        and rank == 1
        and rule_id == "MATERIAL_TEXT_CHANGED_001"
        and source_sim >= 0.84
        and (not proposal.get("raw_source_fallback") or has_strong_sub_finding)
    ):
        return True, "rank1_source_similarity_gte_0.84"
    if proposal.get("raw_source_fallback") and rule_id == "MATERIAL_TEXT_CHANGED_001":
        if (
            not accepted
            and rank == 1
            and sub_findings
            and has_strong_sub_finding
            and retrieval_float(candidate, "score") >= 100.0
        ):
            return True, "rank1_raw_article_sub_findings"
        if (
            not accepted
            and rank <= 3
            and sub_findings
            and has_strong_sub_finding
            and candidate_doc_prior >= args.provenance_gate_min_best_prior
            and source_sim >= 0.58
        ):
            return True, "raw_article_sub_findings_dominant_document"
        if not accepted and rank == 1 and source_sim >= 0.84 and has_strong_sub_finding:
            return True, "rank1_raw_article_high_source_similarity"
    if (
        not accepted
        and rank == 1
        and rule_id == "NORM_SUBJECT_CHANGED_001"
        and source_sim >= 0.88
        and not sub_findings
    ):
        return False, "subject_parser_variation_high_text_similarity"
    if (
        not accepted
        and rank == 1
        and rule_id == "NORM_SUBJECT_CHANGED_001"
        and source_sim >= 0.76
        and subject_is_materially_different(proposal, existing)
    ):
        return True, "rank1_material_subject_role_change"
    if (
        not accepted
        and rank == 1
        and rule_id == "NORM_SUBJECT_CHANGED_001"
        and source_sim >= 0.78
        and (has_numeric_sub_finding or has_marker_sub_finding)
    ):
        return True, "rank1_source_similarity_gte_0.78"
    return accepted, reason


def load_or_generate_assertions(args: argparse.Namespace) -> tuple[Path, list[dict[str, Any]], bool]:
    target_json = default_proposal_json(args)
    fallback_doc_id = proposal_doc_id(args.proposal_txt or target_json)
    if target_json.exists() and not args.overwrite_assertions:
        raw = json.loads(target_json.read_text(encoding="utf-8"))
        assertions = normalize_assertion_root(raw, fallback_doc_id=fallback_doc_id, source_path=str(args.proposal_txt or target_json))
        if args.proposal_txt and args.proposal_txt.exists():
            text = strip_qa_markers(read_text(args.proposal_txt))
            assertions = attach_document_context(assertions, text)
        if args.raw_article_fallback and args.proposal_txt and args.proposal_txt.exists():
            assertions = supplement_raw_article_assertions(assertions, text, fallback_doc_id, str(args.proposal_txt))
        return target_json, assertions, False

    if not args.generate:
        raise SystemExit(
            f"Proposal assertions do not exist: {target_json}. "
            "Pass --generate with --proposal-txt, or pass --proposal-json."
        )
    assertions = generate_proposal_assertions(args, target_json)
    if args.proposal_txt and args.proposal_txt.exists():
        text = strip_qa_markers(read_text(args.proposal_txt))
        assertions = attach_document_context(assertions, text)
    if args.raw_article_fallback and args.proposal_txt and args.proposal_txt.exists():
        assertions = supplement_raw_article_assertions(assertions, text, fallback_doc_id, str(args.proposal_txt))
    return target_json, assertions, True


def finding_from_candidate(
    *,
    case_id: str,
    proposal_index: int,
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    candidate_row: Any,
    existing: dict[str, Any],
    rule_result: dict[str, Any],
    rank: int,
    auto_accepted: bool,
    auto_reason: str,
    verifier_cache: dict[str, dict[str, Any]],
    sub_findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    route = route_rule_result(rule_result, auto_accepted)
    if route["route"] in {"ignore", "no_conflict"}:
        return None

    key = verifier_key(case_id, candidate["assertion_uid"], rank)
    cached = verifier_cache.get(key)
    verifier_result = cached.get("verifier_result") if cached else None
    verifier_error = cached.get("error") if cached else ""

    final_status = "needs_verifier"
    final_reason = route["reason"]
    final_source = "policy"
    if route["route"] == "auto_final":
        final_status = "conflict"
        final_source = "rule"
    elif route["route"] == "verify" and verifier_result:
        gate = final_accepts_verifier_conflict(rule_result, verifier_result)
        final_status = gate["final_status"]
        final_reason = gate["reason"]
        final_source = "verifier"
    elif route["route"] == "verify" and verifier_error:
        final_status = "verifier_error"
        final_reason = verifier_error
        final_source = "verifier"

    return {
        "case_id": case_id,
        "proposal_index": proposal_index,
        "proposal_assertion_id": proposal.get("id") or proposal.get("assertion_id"),
        "rank": rank,
        "retrieval": {
            "score": candidate["score"],
            "text_score": candidate.get("text_score"),
            "metadata_score": candidate.get("metadata_score"),
            "doc_prior_score": candidate.get("doc_prior_score", 0.0),
            "context_score": candidate.get("context_score", 0.0),
            "source_similarity_score": candidate.get("source_similarity_score"),
            "numeric_overlap_score": candidate.get("numeric_overlap_score"),
            "location_score": candidate.get("location_score"),
        },
        "final_status": final_status,
        "final_source": final_source,
        "final_reason": final_reason,
        "route": route,
        "auto_accepted": auto_accepted,
        "auto_reason": auto_reason,
        "rule_result": {
            "rule_id": rule_result.get("rule_id"),
            "preliminary_verdict": rule_result.get("preliminary_verdict"),
            "confidence": rule_result.get("confidence"),
            "conflict_type": rule_result.get("conflict_type"),
            "slot_diffs": rule_result.get("slot_diffs", []),
            "applicability": rule_result.get("applicability", {}),
            "reason": rule_result.get("reason", ""),
        },
        "sub_findings": sub_findings if sub_findings is not None else raw_article_sub_findings(proposal, candidate_row, existing),
        "verifier_result": verifier_result or {},
        "verifier_cache_file": cached.get("source_file") if cached else "",
        "proposal": assertion_view(proposal),
        "existing": assertion_view(existing),
        "existing_source": source_ref(candidate_row),
        "evidence": {
            "proposal_quote": short_text(proposal.get("source_text")),
            "existing_quote": short_text(existing.get("source_text")),
        },
    }


def evaluate_proposal_assertion(
    con: Any,
    proposal: dict[str, Any],
    proposal_index: int,
    args: argparse.Namespace,
    verifier_cache: dict[str, dict[str, Any]],
    doc_priors: dict[str, float],
) -> dict[str, Any]:
    case_id = f"{proposal.get('doc_id') or 'PROPOSAL'}_{proposal_index:04d}"
    findings: list[dict[str, Any]] = []
    candidates = apply_doc_context_priors(retrieve(con, proposal, args.top_k), doc_priors)
    fallback_items = source_article_fallback_candidates(con, proposal, candidates, doc_priors)
    fallback_by_uid = {candidate["assertion_uid"]: (existing, row) for candidate, existing, row in fallback_items}
    combined_candidates = candidates + [candidate for candidate, _, _ in fallback_items]
    combined_candidates.sort(
        key=lambda item: (
            retrieval_float(item, "score"),
            retrieval_float(item, "doc_prior_score"),
            retrieval_float(item, "source_similarity_score"),
        ),
        reverse=True,
    )
    seen_candidate_uids: set[str] = set()
    for rank, candidate in enumerate(combined_candidates, 1):
        if rank > args.max_rule_rank and not candidate.get("source_article_fallback"):
            continue
        if candidate["assertion_uid"] in seen_candidate_uids:
            continue
        seen_candidate_uids.add(candidate["assertion_uid"])
        if candidate["assertion_uid"] in fallback_by_uid:
            existing, candidate_row = fallback_by_uid[candidate["assertion_uid"]]
        else:
            candidate_row = get_assertion_row(con, candidate["assertion_uid"])
            existing = row_to_assertion(candidate_row)
        rule_result = analyze_pair(proposal, existing, args.as_of_date)
        if rule_result.get("preliminary_verdict") != "possible_conflict":
            continue
        sub_findings = raw_article_sub_findings(proposal, candidate_row, existing)
        auto_accepted, auto_reason = auto_accept_finding(rule_result, rank)
        auto_accepted, auto_reason = adjust_auto_accept_with_retrieval(
            proposal, candidate, existing, rule_result, rank, auto_accepted, auto_reason, args, doc_priors, sub_findings
        )
        finding = finding_from_candidate(
            case_id=case_id,
            proposal_index=proposal_index,
            proposal=proposal,
            candidate=candidate,
            candidate_row=candidate_row,
            existing=existing,
            rule_result=rule_result,
            rank=rank,
            auto_accepted=auto_accepted,
            auto_reason=auto_reason,
            verifier_cache=verifier_cache,
            sub_findings=sub_findings,
        )
        if finding:
            findings.append(finding)

    conflicts = [item for item in findings if item["final_status"] == "conflict"]
    needs_verifier = [item for item in findings if item["final_status"] == "needs_verifier"]
    uncertain = [item for item in findings if item["final_status"] == "uncertain"]
    final_status = "conflict" if conflicts else ("needs_verifier" if needs_verifier else ("uncertain" if uncertain else "no_conflict"))
    return {
        "case_id": case_id,
        "proposal_index": proposal_index,
        "proposal_assertion_id": proposal.get("id") or proposal.get("assertion_id"),
        "final_conflict": bool(conflicts),
        "final_status": final_status,
        "proposal": assertion_view(proposal),
        "findings": findings,
        "counts": {
            "findings": len(findings),
            "conflicts": len(conflicts),
            "needs_verifier": len(needs_verifier),
            "uncertain": len(uncertain),
        },
    }


def summarize(cases: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter()
    status_counts = Counter()
    finding_status_counts = Counter()
    needs_by_rule = Counter()
    conflicts_by_rule = Counter()

    for case in cases:
        status_counts[case["final_status"]] += 1
        counts["proposal_assertions"] += 1
        counts["assertions_with_findings"] += int(bool(case["findings"]))
        counts["assertions_with_conflict"] += int(case["final_conflict"])
        counts["assertions_needing_verifier"] += int(case["final_status"] == "needs_verifier")
        for finding in case["findings"]:
            status = finding["final_status"]
            rule_id = finding["rule_result"]["rule_id"]
            counts["findings"] += 1
            finding_status_counts[status] += 1
            if status == "conflict":
                counts["conflict_findings"] += 1
                conflicts_by_rule[rule_id] += 1
            if status == "duplicate_conflict":
                counts["duplicate_conflict_findings"] += 1
            if status == "needs_verifier":
                counts["needs_verifier_findings"] += 1
                needs_by_rule[rule_id] += 1
    return {
        "counts": dict(counts),
        "status_counts": dict(status_counts),
        "finding_status_counts": dict(finding_status_counts),
        "conflicts_by_rule": dict(conflicts_by_rule),
        "needs_verifier_by_rule": dict(needs_by_rule),
    }


def verifier_queue_payload(cases: list[dict[str, Any]]) -> dict[str, Any]:
    tasks = []
    for case in cases:
        for finding in case["findings"]:
            if finding["final_status"] != "needs_verifier":
                continue
            src = finding["existing_source"]
            retrieval = finding["retrieval"]
            tasks.append(
                {
                    "case_id": finding["case_id"],
                    "split": "real_proposal",
                    "mutation": "real_proposal",
                    "expected_case_conflict": False,
                    "expected_candidate_conflict": False,
                    "gold_existing_assertion_id": "",
                    "rank": finding["rank"],
                    "assertion_uid": src["assertion_uid"],
                    "assertion_id": src["assertion_id"],
                    "doc_id": src["doc_id"],
                    "retrieval_score": retrieval.get("score"),
                    "text_score": retrieval.get("text_score"),
                    "metadata_score": retrieval.get("metadata_score"),
                    "doc_prior_score": retrieval.get("doc_prior_score"),
                    "context_score": retrieval.get("context_score"),
                    "source_similarity_score": retrieval.get("source_similarity_score"),
                    "numeric_overlap_score": retrieval.get("numeric_overlap_score"),
                    "location_score": retrieval.get("location_score"),
                    "is_gold": False,
                    "auto_accepted": finding["auto_accepted"],
                    "decision_reason": finding["final_reason"],
                    "rule_result": finding["rule_result"],
                    "proposal_assertion": finding["proposal"],
                    "existing_assertion": finding["existing"],
                }
            )
    return {
        "summary": {
            "counts": {
                "tasks": len(tasks),
                "expected_candidate_conflict": 0,
                "expected_candidate_no_conflict": len(tasks),
            }
        },
        "execute": False,
        "model": "",
        "tasks": tasks,
    }


def proposal_article_for_finding(case: dict[str, Any], finding: dict[str, Any]) -> str:
    proposal = finding.get("proposal") or case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "")
    match = re.search(r"(?:^|_)(?:raw_article_)?([0-9]+[a-zA-Z]*)", assertion_id)
    return match.group(1) if match else ""


def compact_subfinding_signature(finding: dict[str, Any]) -> tuple[Any, ...]:
    parts = []
    for item in finding.get("sub_findings") or []:
        marker_names = tuple(
            sorted(str(diff.get("marker") or "") for diff in (item.get("marker_diffs") or []) if diff.get("marker"))
        )
        parts.append(
            (
                tuple(item.get("reasons") or []),
                tuple(str(value) for value in (item.get("proposal_numbers") or [])),
                tuple(str(value) for value in (item.get("existing_numbers") or [])),
                marker_names,
            )
        )
    return tuple(sorted(parts))


def conflict_delta_key(finding: dict[str, Any]) -> Any:
    rule = finding.get("rule_result") or {}
    if rule.get("rule_id") == "DEADLINE_CONFLICT_001" or rule.get("conflict_type") == "deadline_conflict":
        return ("rule", "deadline_conflict")
    marker_names = tuple(
        sorted(
            {
                str(diff.get("marker") or "")
                for item in finding.get("sub_findings") or []
                for diff in (item.get("marker_diffs") or [])
                if diff.get("marker")
            }
        )
    )
    if marker_names:
        return ("markers", marker_names)
    sub_signature = compact_subfinding_signature(finding)
    if sub_signature:
        return ("sub_findings", sub_signature)
    return ("rule", rule.get("conflict_type") or rule.get("rule_id") or "")


def conflict_signature(case: dict[str, Any], finding: dict[str, Any]) -> tuple[Any, ...]:
    existing_source = finding.get("existing_source") or {}
    existing = finding.get("existing") or {}
    source_doc = str(existing_source.get("doc_id") or existing.get("doc_id") or "")
    source_article = str(existing_source.get("article_num") or existing.get("article_num") or "").strip()
    if not source_article:
        source_article = str(existing.get("article_num") or "").strip()
    return (
        proposal_article_for_finding(case, finding),
        source_doc,
        source_article,
        conflict_delta_key(finding),
    )


def finding_quality_score(finding: dict[str, Any]) -> tuple[float, float, int, int]:
    retrieval = finding.get("retrieval") or {}
    rank = int(finding.get("rank") or 9999)
    source_sim = retrieval_float(retrieval, "source_similarity_score")
    score = retrieval_float(retrieval, "score")
    raw_penalty = 0 if not (finding.get("proposal") or {}).get("raw_source_fallback") else -1
    return (raw_penalty, source_sim, score, -rank)


def duplicate_ref(case: dict[str, Any], finding: dict[str, Any]) -> dict[str, Any]:
    src = finding.get("existing_source") or {}
    return {
        "case_id": finding.get("case_id") or case.get("case_id"),
        "proposal_assertion_id": case.get("proposal_assertion_id") or finding.get("proposal_assertion_id"),
        "rank": finding.get("rank"),
        "rule_id": (finding.get("rule_result") or {}).get("rule_id"),
        "existing_assertion_id": src.get("assertion_id"),
        "doc_id": src.get("doc_id"),
        "article_num": src.get("article_num"),
        "auto_reason": finding.get("auto_reason"),
    }


def deduplicate_conflicts(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[Any, ...], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for case in cases:
        for finding in case.get("findings") or []:
            if finding.get("final_status") != "conflict":
                continue
            grouped[conflict_signature(case, finding)].append((case, finding))

    for signature, pairs in grouped.items():
        if len(pairs) <= 1:
            pairs[0][1]["conflict_signature"] = list(signature)
            pairs[0][1]["dedup_status"] = "unique"
            continue
        canonical_case, canonical_finding = max(pairs, key=lambda pair: finding_quality_score(pair[1]))
        canonical_finding["conflict_signature"] = list(signature)
        canonical_finding["dedup_status"] = "canonical"
        canonical_finding["duplicate_conflicts"] = [
            duplicate_ref(case, finding)
            for case, finding in pairs
            if finding is not canonical_finding
        ]
        for case, finding in pairs:
            if finding is canonical_finding:
                continue
            finding["raw_final_status"] = finding.get("final_status")
            finding["final_status"] = "duplicate_conflict"
            finding["final_reason"] = "duplicate_of_canonical_conflict"
            finding["dedup_status"] = "duplicate"
            finding["deduplicated_into"] = duplicate_ref(canonical_case, canonical_finding)
            finding["conflict_signature"] = list(signature)

    relaxed_grouped: dict[tuple[str, str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for case in cases:
        for finding in case.get("findings") or []:
            if finding.get("final_status") != "conflict":
                continue
            src = finding.get("existing_source") or {}
            relaxed_grouped[
                (
                    proposal_article_for_finding(case, finding),
                    str(src.get("doc_id") or ""),
                    str(src.get("article_num") or ""),
                )
            ].append((case, finding))

    for pairs in relaxed_grouped.values():
        specific_pairs = [
            (case, finding)
            for case, finding in pairs
            if (finding.get("rule_result") or {}).get("rule_id") == "DEADLINE_CONFLICT_001"
        ]
        material_pairs = [
            (case, finding)
            for case, finding in pairs
            if (finding.get("rule_result") or {}).get("rule_id") == "MATERIAL_TEXT_CHANGED_001"
        ]
        if not specific_pairs or not material_pairs:
            continue
        canonical_case, canonical_finding = max(specific_pairs, key=lambda pair: finding_quality_score(pair[1]))
        for case, finding in material_pairs:
            finding["raw_final_status"] = finding.get("final_status")
            finding["final_status"] = "duplicate_conflict"
            finding["final_reason"] = "duplicate_of_specific_conflict_same_article_pair"
            finding["dedup_status"] = "duplicate"
            finding["deduplicated_into"] = duplicate_ref(canonical_case, canonical_finding)

    for case in cases:
        conflicts = [item for item in case.get("findings") or [] if item.get("final_status") == "conflict"]
        needs_verifier = [item for item in case.get("findings") or [] if item.get("final_status") == "needs_verifier"]
        uncertain = [item for item in case.get("findings") or [] if item.get("final_status") == "uncertain"]
        case["final_conflict"] = bool(conflicts)
        case["final_status"] = (
            "conflict" if conflicts else ("needs_verifier" if needs_verifier else ("uncertain" if uncertain else "no_conflict"))
        )
        case["counts"] = {
            "findings": len(case.get("findings") or []),
            "conflicts": len(conflicts),
            "needs_verifier": len(needs_verifier),
            "uncertain": len(uncertain),
        }
    return cases


def write_report(path: Path, payload: dict[str, Any], args: argparse.Namespace) -> None:
    summary = payload["summary"]
    lines = [
        "# Single Proposal Conflict Test",
        "",
        f"- proposal_txt: `{args.proposal_txt or ''}`",
        f"- proposal_json: `{payload['proposal_json']}`",
        f"- db: `{args.db.resolve()}`",
        f"- top_k: `{args.top_k}`",
        f"- max_rule_rank: `{args.max_rule_rank}`",
        f"- as_of_date: `{args.as_of_date}`",
        "",
        "## Counts",
        "",
        "| Counter | Count |",
        "| --- | ---: |",
    ]
    for key, value in summary["counts"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Assertion Status Counts", "", "| Status | Count |", "| --- | ---: |"])
    for key, value in sorted(summary["status_counts"].items()):
        lines.append(f"| {key} | {value} |")
    if summary.get("conflicts_by_rule"):
        lines.extend(["", "## Conflicts By Rule", "", "| Rule | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["conflicts_by_rule"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")
    if summary.get("needs_verifier_by_rule"):
        lines.extend(["", "## Needs Verifier By Rule", "", "| Rule | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["needs_verifier_by_rule"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")

    findings = [
        (case, finding)
        for case in payload["cases"]
        for finding in case["findings"]
        if finding["final_status"] in {"conflict", "needs_verifier", "uncertain"}
    ]
    findings.sort(
        key=lambda pair: (
            {"conflict": 0, "needs_verifier": 1, "uncertain": 2}.get(pair[1]["final_status"], 9),
            pair[0]["proposal_index"],
            pair[1]["rank"],
        )
    )
    if findings:
        lines.extend(["", "## Findings", ""])
    for case, finding in findings[: args.max_md_findings]:
        rule = finding["rule_result"]
        src = finding["existing_source"]
        app = rule.get("applicability") or {}
        verifier = finding.get("verifier_result") or {}
        lines.append(
            f"### `{finding['final_status']}` proposal `{case['proposal_assertion_id']}` "
            f"rank `{finding['rank']}`"
        )
        lines.append(
            f"- rule `{rule.get('rule_id')}` type `{rule.get('conflict_type')}` "
            f"confidence `{rule.get('confidence')}` reason `{finding['final_reason']}`"
        )
        retrieval = finding.get("retrieval") or {}
        lines.append(
            "- retrieval: "
            f"score `{retrieval.get('score')}`; "
            f"text `{retrieval.get('text_score')}`; "
            f"doc_prior `{retrieval.get('doc_prior_score')}`; "
            f"context `{retrieval.get('context_score')}`; "
            f"source_sim `{retrieval.get('source_similarity_score')}`; "
            f"numeric `{retrieval.get('numeric_overlap_score')}`; "
            f"location `{retrieval.get('location_score')}`; "
            f"metadata `{retrieval.get('metadata_score')}`"
        )
        lines.append(f"- source: {format_source_line(src)}")
        lines.append(
            "- applicability: "
            f"same_case `{app.get('same_case')}` score `{app.get('score')}`; "
            f"matched `{compact_list(app.get('matched_dimensions'))}`; "
            f"blocking `{compact_list(app.get('blocking_differences'))}`; "
            f"uncertain `{compact_list(app.get('uncertain_dimensions'))}`"
        )
        lines.append(f"- rule_reason: {short_text(rule.get('reason'), 220)}")
        for diff_line in format_slot_diffs(rule.get("slot_diffs")):
            lines.append(f"- slot_diff: {diff_line}")
        if verifier:
            lines.append(
                f"- verifier: verdict `{verifier.get('verdict')}` confidence `{verifier.get('confidence')}` "
                f"type `{verifier.get('conflict_type')}`"
            )
        for sub in finding.get("sub_findings") or []:
            lines.append(
                "- sub_finding: "
                f"`{','.join(sub.get('reasons') or [])}` "
                f"similarity `{sub.get('similarity')}`"
            )
            lines.append(f"  - proposal: {short_text(sub.get('proposal_sentence'), 220)}")
            lines.append(f"  - existing: {short_text(sub.get('existing_sentence'), 220)}")
        lines.append(f"- proposal: {finding['evidence']['proposal_quote']}")
        lines.append(f"- existing: {finding['evidence']['existing_quote']}")
        lines.append("")
    if len(findings) > args.max_md_findings:
        lines.append(f"_Truncated Markdown findings: {args.max_md_findings}/{len(findings)}. Full data is in JSON._")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    env_values = load_env_file(args.env_file)
    args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url

    proposal_json, assertions, generated = load_or_generate_assertions(args)
    if args.limit_assertions is not None:
        assertions = assertions[: args.limit_assertions]

    out_stem = slug(proposal_json.stem.replace(".assertions", ""))
    out_json = args.out_json or (args.out_dir / f"{out_stem}.conflict_report.json")
    out_md = args.out_md or (args.out_dir / f"{out_stem}.CONFLICT_REPORT.md")
    queue_json = args.out_dir / f"{out_stem}.needs_verifier_queue.json"

    con = connect(args.db)
    doc_priors = build_doc_context_priors(con, assertions, args)
    verifier_cache = load_verifier_cache(args.verifier_json)
    cases = []
    for idx, proposal in enumerate(assertions, 1):
        cases.append(evaluate_proposal_assertion(con, proposal, idx, args, verifier_cache, doc_priors))
        if idx % 25 == 0:
            print(f"Processed proposal assertions {idx}/{len(assertions)}", flush=True)

    cases = deduplicate_conflicts(cases)
    summary = summarize(cases)
    payload = {
        "proposal_txt": str(args.proposal_txt or ""),
        "proposal_json": str(proposal_json),
        "generated_assertions": generated,
        "doc_context_priors": doc_priors,
        "summary": summary,
        "cases": cases,
    }
    write_json(out_json, payload)
    write_report(out_md, payload, args)
    write_json(queue_json, verifier_queue_payload(cases))
    print(
        f"Done. proposal_assertions={summary['counts'].get('proposal_assertions', 0)}, "
        f"conflict_findings={summary['counts'].get('conflict_findings', 0)}, "
        f"needs_verifier_findings={summary['counts'].get('needs_verifier_findings', 0)} -> {out_md}",
        flush=True,
    )
    print(f"Verifier queue: {queue_json}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
