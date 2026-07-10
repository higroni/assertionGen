#!/usr/bin/env python3
"""Run the conflict pipeline for one real proposal document."""

from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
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
from pair_model_runtime import (
    DEFAULT_PAIR_BERT_MODEL_DIR,
    DEFAULT_PAIR_MODEL,
    DEFAULT_PAIR_MODEL_METADATA,
    DEFAULT_PAIR_STACK_EVAL,
    PairModelScorer,
    PairStackScorer,
    PairStackServiceClient,
    unavailable_pair_model_payload,
)
from rule_engine import analyze_pair


DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_DIR = Path("proposal_test_output")
DEFAULT_LEGALFILES_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES")
RETRIEVAL_CACHE_VERSION = "retrieval_cache_v1"


class TimingLog:
    def __init__(self, *, enabled: bool = True, detail: str = "assertion") -> None:
        self.enabled = enabled
        self.detail = detail
        self.started = time.perf_counter()
        self.totals: Counter[str] = Counter()
        self.counts: Counter[str] = Counter()
        self.events: list[dict[str, Any]] = []

    def _should_print(self, name: str) -> bool:
        if not self.enabled:
            return False
        if self.detail == "none":
            return False
        if self.detail == "phase":
            return name.startswith("main.") or name in {
                "load_or_generate_assertions",
                "build_doc_context_priors",
                "deduplicate_conflicts",
                "build_formal_review",
                "write_outputs",
            }
        return True

    @contextlib.contextmanager
    def span(self, name: str, **fields: Any) -> Any:
        start = time.perf_counter()
        if self._should_print(name):
            suffix = " ".join(f"{key}={value}" for key, value in fields.items() if value not in {None, ""})
            print(f"[timing] START {name}{(' ' + suffix) if suffix else ''}", flush=True)
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start
            self.totals[name] += elapsed
            self.counts[name] += 1
            event = {
                "name": name,
                "elapsed_seconds": round(elapsed, 6),
                "at_seconds": round(time.perf_counter() - self.started, 6),
            }
            event.update({key: value for key, value in fields.items() if value not in {None, ""}})
            self.events.append(event)
            if self._should_print(name):
                print(f"[timing] END {name} elapsed={elapsed:.3f}s", flush=True)

    def add_event(self, name: str, elapsed: float, **fields: Any) -> None:
        self.totals[name] += elapsed
        self.counts[name] += 1
        event = {
            "name": name,
            "elapsed_seconds": round(elapsed, 6),
            "at_seconds": round(time.perf_counter() - self.started, 6),
        }
        event.update({key: value for key, value in fields.items() if value not in {None, ""}})
        self.events.append(event)

    def payload(self) -> dict[str, Any]:
        total_elapsed = time.perf_counter() - self.started
        by_name = {
            name: {
                "seconds": round(seconds, 6),
                "count": self.counts[name],
                "avg_seconds": round(seconds / max(1, self.counts[name]), 6),
            }
            for name, seconds in sorted(self.totals.items(), key=lambda item: (-item[1], item[0]))
        }
        return {
            "total_elapsed_seconds": round(total_elapsed, 6),
            "by_name": by_name,
            "events": self.events,
        }


NULL_TIMING = TimingLog(enabled=False, detail="none")


def file_fingerprint(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {"path": str(path or ""), "mtime": None, "size": None}
    stat = path.stat()
    return {"path": str(path), "mtime": round(stat.st_mtime, 6), "size": stat.st_size}


def text_hash(value: str) -> str:
    return hashlib.sha256((value or "").encode("utf-8", errors="ignore")).hexdigest()


def proposal_cache_key(proposal: dict[str, Any]) -> str:
    proposal_id = str(proposal.get("id") or proposal.get("assertion_id") or "")
    return proposal_id or text_hash(str(proposal.get("source_text") or ""))


def proposal_cache_signature(proposal: dict[str, Any]) -> str:
    parts = [
        str(proposal.get("source_text") or ""),
        json.dumps(proposal.get("subject") or {}, ensure_ascii=False, sort_keys=True),
        json.dumps(proposal.get("action") or {}, ensure_ascii=False, sort_keys=True),
        json.dumps(proposal.get("object") or {}, ensure_ascii=False, sort_keys=True),
        json.dumps(proposal.get("scope") or {}, ensure_ascii=False, sort_keys=True),
    ]
    return text_hash("\n".join(parts))


def retrieval_cache_meta(args: argparse.Namespace, proposal_json: Path) -> dict[str, Any]:
    return {
        "version": RETRIEVAL_CACHE_VERSION,
        "db": file_fingerprint(args.db),
        "proposal_json": file_fingerprint(proposal_json),
        "top_k": args.top_k,
        "retrieve_internal_pool": args.retrieve_internal_pool,
        "char_similarity_limit": args.char_similarity_limit,
    }


def default_retrieval_cache_file(args: argparse.Namespace, out_stem: str) -> Path:
    if args.retrieval_cache_file:
        return args.retrieval_cache_file
    return args.out_dir / f"{out_stem}.retrieval_cache.json"


def load_retrieval_cache(path: Path, meta: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return {"meta": meta, "items": {}}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"meta": meta, "items": {}}
    if payload.get("meta") != meta or not isinstance(payload.get("items"), dict):
        return {"meta": meta, "items": {}}
    return payload


def save_retrieval_cache(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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
    parser.add_argument(
        "--proposal-assertion-origin",
        choices=["auto", "trusted", "api", "local"],
        default="auto",
        help="Trust profile for proposal assertions. Use api for assertions generated by the API but loaded from disk.",
    )
    parser.add_argument(
        "--api-generated-auto-final",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Allow API-generated proposal assertions to become final red conflicts from rules alone.",
    )
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--max-output-tokens", type=int, default=32000)
    parser.add_argument("--chunk-articles", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-chunk-chars", type=int, default=7000)
    parser.add_argument("--max-chunk-articles", type=int, default=6)
    parser.add_argument("--raw-article-fallback", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--source-article-fallback", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--source-article-fallback-direct", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--retrieve-internal-pool", type=int, default=160)
    parser.add_argument("--char-similarity-limit", type=int, default=80)
    parser.add_argument("--retrieval-cache", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--retrieval-cache-file", type=Path, default=None)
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
    parser.add_argument(
        "--document-type",
        choices=["proposal", "consolidated_test"],
        default="proposal",
        help="Input kind for formal review. Use consolidated_test for existing/consolidated acts used as no-conflict tests.",
    )
    parser.add_argument("--verifier-json", action="append", type=Path, default=[])
    parser.add_argument("--pair-model", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--pair-model-path", type=Path, default=DEFAULT_PAIR_MODEL)
    parser.add_argument("--pair-model-metadata", type=Path, default=DEFAULT_PAIR_MODEL_METADATA)
    parser.add_argument("--pair-model-promote", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--pair-stack", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--pair-stack-eval", type=Path, default=DEFAULT_PAIR_STACK_EVAL)
    parser.add_argument("--pair-bert-model-dir", type=Path, default=DEFAULT_PAIR_BERT_MODEL_DIR)
    parser.add_argument("--pair-stack-mode", choices=["red", "candidate", "f1"], default="f1")
    parser.add_argument("--pair-bert-max-length", type=int, default=384)
    parser.add_argument("--pair-stack-service-url", default="")
    parser.add_argument("--pair-stack-service-timeout", type=float, default=60.0)
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    parser.add_argument("--max-md-findings", type=int, default=80)
    parser.add_argument("--timing-log", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--timing-detail", choices=["none", "phase", "assertion"], default="assertion")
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


def iter_article_headers(text: str) -> list[dict[str, Any]]:
    headers: list[dict[str, Any]] = []
    header_re = re.compile(r"(?im)^\s*(?:\u010clan|Clan)\s+(\d+[a-zA-Z]*)\s*(\.?)")
    for match in header_re.finditer(text or ""):
        headers.append(
            {
                "article": match.group(1),
                "has_period": match.group(2) == ".",
                "line": (text[: match.start()].count("\n") + 1),
                "text": match.group(0).strip(),
            }
        )
    return headers


def compact_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


@lru_cache(maxsize=200_000)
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


NOOP_EXTRA_TOKENS = {
    "akt",
    "akta",
    "broj",
    "clan",
    "clana",
    "drzavni",
    "drzavnih",
    "glasnik",
    "glasniku",
    "kategorizacija",
    "motoputevi",
    "nisu",
    "odredbe",
    "opis",
    "oznaka",
    "preciscen",
    "prepis",
    "put",
    "puta",
    "puteva",
    "putevi",
    "red",
    "reda",
    "redni",
    "republike",
    "rs",
    "sluzbeni",
    "sluzbenom",
    "srbije",
    "tekst",
    "unete",
}

MATERIAL_EXTRA_MARKERS = (
    "duzan",
    "duzna",
    "duzni",
    "kazn",
    "mora",
    "moze",
    "nadlez",
    "ne moze",
    "ne sme",
    "obavezan",
    "obavezna",
    "propisuje",
    "rok",
    "stupa",
    "utvrdjuje",
    "zabran",
)


def normalize_material_delta_text(value: str) -> str:
    normalized = normalize_without_list_markers(value)
    normalized = re.sub(r"^\s*clan\s+\d+[a-z]?\b\s*", " ", normalized)
    normalized = re.sub(r"\bredakcijski\s+preciscen\s+tekst\b", " ", normalized)
    return compact_ws(normalized)


def containment_extra(longer: str, shorter: str) -> str | None:
    padded_longer = f" {longer} "
    padded_shorter = f" {shorter} "
    index = padded_longer.find(padded_shorter)
    if index < 0:
        return None
    before = padded_longer[:index]
    after = padded_longer[index + len(padded_shorter) :]
    return compact_ws(f"{before} {after}")


def is_non_material_extra(extra: str) -> bool:
    extra = compact_ws(extra)
    if not extra:
        return True
    if any(marker in extra for marker in MATERIAL_EXTRA_MARKERS):
        return False
    tokens = extra.split()
    if "sluzbeni" in tokens and "glasnik" in tokens:
        tokens = [token for token in tokens if not token.isdigit()]
    if not tokens:
        return True
    return all(token in NOOP_EXTRA_TOKENS or re.fullmatch(r"[ivxlcdm]+[abm]?", token) for token in tokens)


def source_text_contains_existing_norm(left: str, right: str) -> bool:
    left_norm = normalize_material_delta_text(left)
    right_norm = normalize_material_delta_text(right)
    if not left_norm or not right_norm or left_norm == right_norm:
        return False
    return containment_extra(left_norm, right_norm) is not None


def source_text_one_contains_other(left: str, right: str) -> bool:
    return source_text_contains_existing_norm(left, right) or source_text_contains_existing_norm(right, left)


def source_text_has_no_material_delta(left: str, right: str) -> bool:
    left_norm = normalize_material_delta_text(left)
    right_norm = normalize_material_delta_text(right)
    if not left_norm or not right_norm:
        return False
    if left_norm == right_norm:
        return True
    shorter, longer = sorted((left_norm, right_norm), key=len)
    extra = containment_extra(longer, shorter)
    if extra is not None:
        return is_non_material_extra(extra)
    return len(shorter) >= 120 and shorter in longer


@lru_cache(maxsize=50_000)
def sentence_units_cached(text: str) -> tuple[str, ...]:
    text = compact_ws(text.replace("*", " "))
    parts = []
    for sentence in SENTENCE_SPLIT_RE.split(text):
        sentence = compact_ws(sentence)
        if len(sentence) >= 18:
            parts.append(sentence)
    return tuple(parts)


def sentence_units(text: str) -> list[str]:
    return list(sentence_units_cached(text or ""))


@lru_cache(maxsize=200_000)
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


@lru_cache(maxsize=200_000)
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


ARTICLE_LEVEL_STRONG_MARKERS = {
    "savez",
    "ustav",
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
    "vlasnik privrednog lica",
    "poverilac za zastitu informacija",
    "korisnik prirodnog lekovitog faktora",
}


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


ARTICLE_TEXT_BY_SOURCE_CACHE: dict[str, dict[str, str]] = {}


def article_text_map_for_source(source_path: str) -> dict[str, str]:
    path = resolve_existing_source_path(source_path)
    if not path:
        return {}
    cache_key = str(path)
    cached = ARTICLE_TEXT_BY_SOURCE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    try:
        text = read_text(path)
    except Exception:
        ARTICLE_TEXT_BY_SOURCE_CACHE[cache_key] = {}
        return {}
    article_map = {num: article_text for num, article_text in iter_article_sections(text)}
    ARTICLE_TEXT_BY_SOURCE_CACHE[cache_key] = article_map
    return article_map


def full_existing_article_text(candidate_row: Any) -> str:
    source_path = str(candidate_row["source_path"] or "") if "source_path" in candidate_row.keys() else ""
    article_num = str(candidate_row["article_num"] or "") if "article_num" in candidate_row.keys() else ""
    if not source_path or not article_num:
        return ""
    return article_text_map_for_source(source_path).get(article_num, "")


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
    article_marker_diffs = [
        diff
        for diff in named_marker_changes(str(proposal.get("source_text") or ""), existing_article)
        if diff.get("marker") in ARTICLE_LEVEL_STRONG_MARKERS
    ]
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
    fallback_origin = assertions[0].get("proposal_assertion_origin") if assertions else "local_article_fallback"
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
                "proposal_assertion_origin": fallback_origin,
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
    assertions = mark_proposal_assertion_origin(assertions, "api_generated")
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


ORIGIN_ALIASES = {
    "trusted": "trusted_precomputed",
    "api": "api_generated",
    "local": "local_article_fallback",
}


def resolve_proposal_assertion_origin(args: argparse.Namespace, *, generated: bool) -> str:
    requested = str(getattr(args, "proposal_assertion_origin", "auto") or "auto")
    if requested != "auto":
        return ORIGIN_ALIASES.get(requested, requested)
    if generated:
        return "api_generated"
    return "trusted_precomputed"


def mark_proposal_assertion_origin(assertions: list[dict[str, Any]], origin: str) -> list[dict[str, Any]]:
    for assertion in assertions:
        assertion.setdefault("proposal_assertion_origin", origin)
    return assertions


def proposal_assertion_origin(proposal: dict[str, Any]) -> str:
    origin = str(proposal.get("proposal_assertion_origin") or "").strip()
    if origin:
        return origin
    if proposal.get("raw_source_fallback"):
        return "local_article_fallback"
    return "trusted_precomputed"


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


def has_age_limit_text(text: str) -> bool:
    normalized = normalize_light(text)
    return bool(re.search(r"\b(?:do|od|najvise do)?\s*\d{1,3}\s+godin[aeu]\s+starosti\b", normalized))


def proposal_is_prefix_of_existing(proposal_text: str, existing_text: str) -> bool:
    proposal_norm = normalize_light(proposal_text)
    existing_norm = normalize_light(existing_text)
    return len(proposal_norm) >= 120 and len(existing_norm) > len(proposal_norm) + 40 and existing_norm.startswith(proposal_norm)


SERBIAN_MONTHS = {
    "januar": 1,
    "januara": 1,
    "februar": 2,
    "februara": 2,
    "mart": 3,
    "marta": 3,
    "april": 4,
    "aprila": 4,
    "maj": 5,
    "maja": 5,
    "jun": 6,
    "juna": 6,
    "jul": 7,
    "jula": 7,
    "avgust": 8,
    "avgusta": 8,
    "septembar": 9,
    "septembra": 9,
    "oktobar": 10,
    "oktobra": 10,
    "novembar": 11,
    "novembra": 11,
    "decembar": 12,
    "decembra": 12,
}


FORMAL_DATE_RE = re.compile(
    r"\b(\d{1,2})\.\s*"
    r"(januar(?:a)?|februar(?:a)?|mart(?:a)?|april(?:a)?|maj(?:a)?|jun(?:a)?|jul(?:a)?|"
    r"avgust(?:a)?|septembar(?:a)?|oktobar(?:a)?|novembar(?:a)?|decembar(?:a)?)\s+"
    r"(\d{4})\.?\s*godine",
    re.IGNORECASE,
)


def parse_as_of_date(value: str) -> date:
    try:
        year, month, day = (int(part) for part in value.split("-", 2))
        return date(year, month, day)
    except Exception:
        return date.today()


def iter_serbian_dates(text: str) -> list[tuple[str, date]]:
    dates: list[tuple[str, date]] = []
    for match in FORMAL_DATE_RE.finditer(text or ""):
        day = int(match.group(1))
        month = SERBIAN_MONTHS.get(normalize_light(match.group(2)).replace(" ", ""), 0)
        year = int(match.group(3))
        if not month:
            continue
        try:
            dates.append((match.group(0), date(year, month, day)))
        except ValueError:
            continue
    return dates


def build_doc_context_priors(
    con: Any,
    assertions: list[dict[str, Any]],
    args: argparse.Namespace,
    persistent_cache: dict[str, Any] | None = None,
) -> tuple[dict[str, float], dict[str, list[dict[str, Any]]]]:
    retrieval_cache: dict[str, list[dict[str, Any]]] = {}
    persistent_items = (persistent_cache or {}).setdefault("items", {})
    timing: TimingLog = getattr(args, "timing", NULL_TIMING)
    if not args.doc_context_prior:
        return {}, retrieval_cache
    evidence: Counter[str] = Counter()
    for proposal in assertions:
        proposal_id = proposal_cache_key(proposal)
        signature = proposal_cache_signature(proposal)
        cached_item = persistent_items.get(proposal_id)
        if cached_item and cached_item.get("signature") == signature and isinstance(cached_item.get("candidates"), list):
            candidates = [dict(candidate) for candidate in cached_item["candidates"]]
            timing.add_event("method.retrieve_persistent_cache", 0.0, proposal_id=proposal_id, cache_hit=True, candidates=len(candidates))
        else:
            started = time.perf_counter()
            candidates = retrieve(
                con,
                proposal,
                args.top_k,
                internal_pool=args.retrieve_internal_pool,
                char_similarity_limit=args.char_similarity_limit,
            )
            timing.add_event(
                "method.retrieve_for_doc_priors",
                time.perf_counter() - started,
                proposal_id=proposal_id,
                cache_hit=False,
                candidates=len(candidates),
            )
            if args.retrieval_cache and proposal_id:
                persistent_items[proposal_id] = {"signature": signature, "candidates": candidates}
        if proposal_id:
            retrieval_cache[proposal_id] = [dict(candidate) for candidate in candidates]
        if not candidates:
            continue
        best = candidates[0]
        source_sim = retrieval_float(best, "source_similarity_score")
        score = retrieval_float(best, "score")
        doc_id = str(best.get("doc_id") or "")
        if doc_id and source_sim >= args.doc_prior_min_source_sim and score >= args.doc_prior_min_score:
            evidence[doc_id] += source_sim
    doc_priors = {
        doc_id: round(min(args.doc_prior_max_boost, value * args.doc_prior_weight), 3)
        for doc_id, value in evidence.items()
        if value >= args.doc_prior_min_evidence
    }
    return doc_priors, retrieval_cache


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


def is_public_interest_declaration(text: str) -> bool:
    return "delatnost od opsteg interesa" in normalize_light(text)


def is_risk_environment_clause(text: str) -> bool:
    normalized = normalize_light(text)
    return (
        "na nacin kojim se obezbed" in normalized
        and "najmanji rizik" in normalized
        and "zivota i zdravlja ljudi" in normalized
        and "zivotne sredine" in normalized
    )


def is_alignment_deadline_clause(text: str) -> bool:
    normalized = normalize_light(text)
    return (
        "usklad" in normalized
        and "odredbama ovog" in normalized
        and "stupanja na snagu" in normalized
    )


def is_generic_adoption_deadline_clause(text: str) -> bool:
    normalized = normalize_light(text)
    return "donece se" in normalized and "roku" in normalized and "stupanja na snagu" in normalized


def has_self_reference_exception(text: str) -> bool:
    normalized = normalize_light(text)
    return (
        "osim ako ovim zakonom nije drukcije odredeno" in normalized
        or "osim ako ovim zakonom nije drukcije odredjeno" in normalized
        or "ako ovim zakonom nije drukcije odredeno" in normalized
        or "ako ovim zakonom nije drukcije odredjeno" in normalized
    )


def is_scope_article_template(text: str) -> bool:
    normalized = normalize_light(text)
    return normalized.startswith("ovim zakonom ureduju se") or (
        normalized.startswith("clan") and "ovim zakonom ureduju se" in normalized[:80]
    )


def generic_cross_act_boilerplate_reason(
    proposal: dict[str, Any],
    existing: dict[str, Any],
    rule_result: dict[str, Any],
    *,
    best_doc_prior: float,
    min_doc_prior: float,
) -> str:
    if proposal_assertion_origin(proposal) not in {"api_generated", "local_article_fallback"}:
        return ""
    if best_doc_prior >= min_doc_prior:
        return ""
    proposal_text = str(proposal.get("source_text") or "")
    existing_text = str(existing.get("source_text") or "")
    rule_id = str(rule_result.get("rule_id") or "")
    if is_commencement_article_text(proposal_text) and is_commencement_article_text(existing_text):
        return "generic_commencement_cross_act"
    if is_self_referential_implementing_deadline(proposal_text) and (
        is_self_referential_implementing_deadline(existing_text) or is_generic_adoption_deadline_clause(existing_text)
    ):
        return "generic_implementing_deadline_cross_act"
    if is_alignment_deadline_clause(proposal_text) and (
        is_alignment_deadline_clause(existing_text) or has_self_reference_exception(existing_text)
    ):
        if has_self_reference_exception(proposal_text) or rule_id in {
            "MATERIAL_TEXT_CHANGED_001",
            "DEADLINE_CONFLICT_001",
            "NORM_SUBJECT_CHANGED_001",
        }:
            return "generic_alignment_deadline_cross_act"
    if is_public_interest_declaration(proposal_text) and is_public_interest_declaration(existing_text):
        return "generic_public_interest_declaration_cross_act"
    if is_risk_environment_clause(proposal_text) and is_risk_environment_clause(existing_text):
        return "generic_risk_environment_clause_cross_act"
    if is_scope_article_template(proposal_text) and is_scope_article_template(existing_text):
        return "generic_scope_article_cross_act"
    return ""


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
    only_text_sub_finding = has_text_sub_finding and not has_numeric_sub_finding and not has_marker_sub_finding and not has_negation_sub_finding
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
    cross_article_commencement_material = (
        rule_id == "MATERIAL_TEXT_CHANGED_001"
        and proposal_article
        and existing_article
        and proposal_article != existing_article
        and is_source_article_fallback
        and is_commencement_article_text(str(proposal.get("source_text") or ""))
    )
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
    generic_boilerplate_reason = generic_cross_act_boilerplate_reason(
        proposal,
        existing,
        rule_result,
        best_doc_prior=best_doc_prior,
        min_doc_prior=args.provenance_gate_min_best_prior,
    )
    if generic_boilerplate_reason:
        return False, generic_boilerplate_reason
    if accepted and raw_without_specific_sub_findings:
        return False, "raw_article_without_specific_sub_findings"
    if raw_cross_article_weak_match:
        return False, "raw_cross_article_weak_material_match"
    if cross_article_commencement_material:
        return False, "cross_article_commencement_routed_to_formal_review"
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
    if (
        rule_id == "MATERIAL_TEXT_CHANGED_001"
        and is_commencement_article_text(str(proposal.get("source_text") or ""))
        and is_commencement_article_text(str(existing.get("source_text") or ""))
        and not has_numeric_sub_finding
    ):
        return False, "commencement_text_delta_not_substantive_conflict"
    if rule_id == "MATERIAL_TEXT_CHANGED_001" and source_sim >= 0.90 and only_text_sub_finding:
        return False, "high_similarity_text_delta_without_legal_marker"
    if rule_id == "MATERIAL_TEXT_CHANGED_001" and source_sim < 0.54 and has_numeric_sub_finding and not has_marker_sub_finding and not has_negation_sub_finding:
        return False, "low_similarity_numeric_delta_without_marker"
    if (
        rule_id == "MATERIAL_TEXT_CHANGED_001"
        and has_numeric_sub_finding
        and not has_marker_sub_finding
        and not has_negation_sub_finding
        and has_age_limit_text(str(proposal.get("source_text") or ""))
        and has_age_limit_text(str(existing.get("source_text") or ""))
    ):
        return False, "age_limit_delta_not_deadline_or_material_conflict"
    if rule_id == "NORM_SUBJECT_CHANGED_001" and has_numeric_sub_finding and not has_marker_sub_finding and not has_text_sub_finding:
        return False, "subject_change_numeric_delta_only"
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
    if (
        accepted
        and rule_id == "SANCTION_CHANGED_001"
        and source_sim < 0.70
        and not (
            rank == 1
            and proposal_article
            and existing_article
            and proposal_article == existing_article
            and candidate_doc_prior >= args.provenance_gate_min_best_prior
        )
    ):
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
            and has_sentence_sub_finding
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
        assertions = mark_proposal_assertion_origin(
            assertions,
            resolve_proposal_assertion_origin(args, generated=False),
        )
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
    assertions = mark_proposal_assertion_origin(
        assertions,
        resolve_proposal_assertion_origin(args, generated=True),
    )
    if args.proposal_txt and args.proposal_txt.exists():
        text = strip_qa_markers(read_text(args.proposal_txt))
        assertions = attach_document_context(assertions, text)
    if args.raw_article_fallback and args.proposal_txt and args.proposal_txt.exists():
        assertions = supplement_raw_article_assertions(assertions, text, fallback_doc_id, str(args.proposal_txt))
    return target_json, assertions, True


def _pair_model_payload(
    scorer: PairModelScorer | PairStackScorer | PairStackServiceClient,
    args: argparse.Namespace,
    *,
    stack_requested: bool = False,
    stack_loaded: bool = False,
    stack_reason: str = "",
) -> dict[str, Any]:
    raw_thresholds = getattr(scorer, "thresholds", {}) or {}
    thresholds = {
        key: ((value or {}).get("threshold") if isinstance(value, dict) else value)
        for key, value in raw_thresholds.items()
    }
    feature_config = getattr(scorer, "feature_config", {})
    if isinstance(scorer, PairStackScorer):
        feature_config = scorer.tfidf_scorer.feature_config
    elif isinstance(scorer, PairStackServiceClient):
        feature_config = scorer.feature_config
    payload = {
        "enabled": True,
        "loaded": True,
        "model_name": scorer.model_name,
        "model_path": str(getattr(scorer, "model_path", args.pair_model_path)),
        "metadata_path": str(getattr(scorer, "metadata_path", args.pair_model_metadata)),
        "thresholds": thresholds,
        "feature_config": feature_config,
        "promote": bool(args.pair_model_promote),
        "stack_requested": stack_requested,
        "stack_loaded": stack_loaded,
        "stack_reason": stack_reason,
    }
    if isinstance(scorer, PairStackScorer):
        payload.update(
            {
                "model_path": str(scorer.bert_model_dir),
                "metadata_path": str(scorer.stack_eval_path),
                "stack_mode": scorer.selected_mode,
                "stack_strategy": scorer.strategy,
                "stack_weight_bert": scorer.weight_bert,
                "tfidf_model_name": scorer.tfidf_scorer.model_name,
                "tfidf_model_path": str(scorer.tfidf_scorer.model_path),
                "bert_model_dir": str(scorer.bert_model_dir),
                "device": str(scorer.device),
            }
        )
    elif isinstance(scorer, PairStackServiceClient):
        payload.update(
            {
                "model_path": str(scorer.model_path),
                "metadata_path": str(scorer.metadata_path),
                "stack_mode": scorer.selected_mode,
                "stack_strategy": scorer.strategy,
                "stack_weight_bert": scorer.weight_bert,
                "bert_model_dir": str(scorer.health.get("bert_model_dir") or ""),
                "device": scorer.device,
                "loaded_via_service": True,
                "service_url": scorer.service_url,
                "service_pid": scorer.health.get("pid"),
            }
        )
    return payload


def load_pair_model_scorer(args: argparse.Namespace) -> tuple[PairModelScorer | PairStackScorer | PairStackServiceClient | None, dict[str, Any]]:
    if not args.pair_model:
        return None, unavailable_pair_model_payload(args.pair_model_path, args.pair_model_metadata, "disabled_by_cli")
    if not args.pair_model_path.exists():
        return None, unavailable_pair_model_payload(args.pair_model_path, args.pair_model_metadata, "model_file_missing")
    if not args.pair_model_metadata.exists():
        return None, unavailable_pair_model_payload(args.pair_model_path, args.pair_model_metadata, "metadata_file_missing")
    stack_reason = ""
    if args.pair_stack:
        if args.pair_stack_service_url:
            try:
                service_scorer = PairStackServiceClient.load(
                    args.pair_stack_service_url,
                    timeout=args.pair_stack_service_timeout,
                )
            except Exception as exc:
                stack_reason = f"service_load_error: {exc}"
            else:
                return service_scorer, _pair_model_payload(
                    service_scorer,
                    args,
                    stack_requested=True,
                    stack_loaded=True,
                )
        if not args.pair_stack_eval.exists():
            stack_reason = "stack_eval_file_missing"
        elif not args.pair_bert_model_dir.exists():
            stack_reason = "bert_model_dir_missing"
        else:
            try:
                stack_scorer = PairStackScorer.load(
                    tfidf_model_path=args.pair_model_path,
                    tfidf_metadata_path=args.pair_model_metadata,
                    bert_model_dir=args.pair_bert_model_dir,
                    stack_eval_path=args.pair_stack_eval,
                    selected_mode=args.pair_stack_mode,
                    max_length=args.pair_bert_max_length,
                )
            except Exception as exc:
                stack_reason = f"stack_load_error: {exc}"
            else:
                return stack_scorer, _pair_model_payload(
                    stack_scorer,
                    args,
                    stack_requested=True,
                    stack_loaded=True,
                )
    try:
        scorer = PairModelScorer.load(args.pair_model_path, args.pair_model_metadata)
    except Exception as exc:
        return None, unavailable_pair_model_payload(args.pair_model_path, args.pair_model_metadata, f"load_error: {exc}")
    return scorer, _pair_model_payload(
        scorer,
        args,
        stack_requested=bool(args.pair_stack),
        stack_loaded=False,
        stack_reason=stack_reason,
    )


SUPPRESSED_CANDIDATE_REASONS = {
    "age_limit_delta_not_deadline_or_material_conflict",
    "commencement_text_delta_not_substantive_conflict",
    "cross_article_commencement_routed_to_formal_review",
    "high_similarity_text_delta_without_legal_marker",
    "low_similarity_numeric_delta_without_marker",
    "no_material_delta_after_list_marker_normalization",
    "non_dominant_document_when_strong_context_prior",
    "raw_article_without_specific_sub_findings",
    "raw_candidate_not_in_dominant_document_context",
    "raw_cross_article_weak_material_match",
    "source_similarity_below_0.70",
    "generic_commencement_cross_act",
    "generic_implementing_deadline_cross_act",
    "generic_alignment_deadline_cross_act",
    "generic_public_interest_declaration_cross_act",
    "generic_risk_environment_clause_cross_act",
    "generic_scope_article_cross_act",
    "subject_change_numeric_delta_only",
    "subject_parser_variation_high_text_similarity",
    "weak_provenance_against_dominant_document_context",
}

SANCTION_SAME_ARTICLE_MIN_DOC_PRIOR = 8.0


def is_self_referential_implementing_deadline(text: str) -> bool:
    normalized = normalize_light(text)
    if "propisi" not in normalized or "ovog zakona" not in normalized or "donece se" not in normalized:
        return False
    if not any(marker in normalized for marker in ("u roku", "dana", "mesec", "godin")):
        return False
    return (
        "donose na osnovu ovog zakona" in normalized
        or "donose na osnovu ovlascenja iz ovog zakona" in normalized
        or "za sprovodjenje ovog zakona" in normalized
        or "za sprovodenje ovog zakona" in normalized
        or re.search(r"\bpropisi iz cl", normalized) is not None
    )


def should_reject_cross_act_self_reference_deadline(
    proposal: dict[str, Any],
    candidate: dict[str, Any],
    existing: dict[str, Any],
    rule_result: dict[str, Any],
) -> bool:
    rule_id = str(rule_result.get("rule_id") or "")
    if rule_id not in {"MATERIAL_TEXT_CHANGED_001", "DEADLINE_CONFLICT_001"}:
        return False
    if retrieval_float(candidate, "doc_prior_score") >= SANCTION_SAME_ARTICLE_MIN_DOC_PRIOR:
        return False
    proposal_text = str(proposal.get("source_text") or "")
    existing_text = str(existing.get("source_text") or "")
    return is_self_referential_implementing_deadline(proposal_text) and is_self_referential_implementing_deadline(existing_text)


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
    pair_model_assessment: dict[str, Any] | None = None,
    pair_model_promote: bool = True,
    api_generated_auto_final: bool = False,
    sub_findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    if auto_reason in SUPPRESSED_CANDIDATE_REASONS:
        return None

    route = route_rule_result(rule_result, auto_accepted)
    if route["route"] in {"ignore", "no_conflict"}:
        if auto_reason not in {"prefix_omission_routed_to_formal_review", "weak_institution_marker_only"}:
            return None

    rule_id = str(rule_result.get("rule_id") or "")
    same_article_rank1_sanction = (
        rule_id == "SANCTION_CHANGED_001"
        and auto_accepted
        and rank == 1
        and proposal_article_number(proposal)
        and proposal_article_number(proposal) == candidate_article_number(candidate)
        and retrieval_float(candidate, "doc_prior_score") >= SANCTION_SAME_ARTICLE_MIN_DOC_PRIOR
    )

    key = verifier_key(case_id, candidate["assertion_uid"], rank)
    cached = verifier_cache.get(key)
    verifier_result = cached.get("verifier_result") if cached else None
    verifier_error = cached.get("error") if cached else ""

    final_status = "needs_verifier"
    final_reason = route["reason"]
    final_source = "policy"
    if same_article_rank1_sanction:
        final_status = "conflict"
        final_reason = "same_article_rank1_sanction_changed"
        final_source = "rule"
    elif route["route"] in {"ignore", "no_conflict"} and auto_reason in {
        "prefix_omission_routed_to_formal_review",
        "weak_institution_marker_only",
    }:
        final_status = "formal_review"
        final_reason = auto_reason
        final_source = "formal_review"
    elif route["route"] == "auto_final":
        final_status = "conflict"
        final_source = "rule"
    elif route["route"] == "verify" and verifier_result:
        gate = final_accepts_verifier_conflict(rule_result, verifier_result)
        final_status = gate["final_status"]
        final_reason = gate["reason"]
        final_source = "verifier"
        if final_status == "conflict" and should_reject_cross_act_self_reference_deadline(
            proposal, candidate, existing, rule_result
        ):
            final_status = "no_final_conflict"
            final_reason = "self_referential_implementing_deadline_different_act"
            final_source = "policy"
    elif route["route"] == "verify" and verifier_error:
        final_status = "verifier_error"
        final_reason = verifier_error
        final_source = "verifier"

    origin = proposal_assertion_origin(proposal)
    if (
        origin == "api_generated"
        and not api_generated_auto_final
        and final_status == "conflict"
        and final_source == "rule"
        and not same_article_rank1_sanction
    ):
        if verifier_result:
            gate = final_accepts_verifier_conflict(rule_result, verifier_result)
            final_status = gate["final_status"]
            final_reason = gate["reason"]
            final_source = "verifier"
            if final_status == "conflict" and should_reject_cross_act_self_reference_deadline(
                proposal, candidate, existing, rule_result
            ):
                final_status = "no_final_conflict"
                final_reason = "self_referential_implementing_deadline_different_act"
                final_source = "policy"
        else:
            final_status = "needs_verifier"
            final_reason = "api_generated_rule_requires_verifier"
            final_source = "policy"

    if (
        pair_model_promote
        and pair_model_assessment
        and pair_model_assessment.get("bucket") == "red_conflict"
        and final_status in {"needs_verifier", "uncertain"}
    ):
        pair_model_assessment["pre_pair_model_status"] = final_status
        pair_model_assessment["pre_pair_model_source"] = final_source
        pair_model_assessment["pre_pair_model_reason"] = final_reason
        final_status = "conflict"
        final_source = "pair_model"
        final_reason = "pair_model_score_gte_red_threshold"

    return {
        "case_id": case_id,
        "proposal_index": proposal_index,
        "proposal_assertion_id": proposal.get("id") or proposal.get("assertion_id"),
        "proposal_assertion_origin": origin,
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
        "pair_model_assessment": pair_model_assessment or {},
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
    pair_model_scorer: PairModelScorer | PairStackScorer | PairStackServiceClient | None,
    doc_priors: dict[str, float],
    retrieval_cache: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    case_id = f"{proposal.get('doc_id') or 'PROPOSAL'}_{proposal_index:04d}"
    timing: TimingLog = getattr(args, "timing", NULL_TIMING)
    findings: list[dict[str, Any]] = []
    case_started = time.perf_counter()
    phase_started = time.perf_counter()
    proposal_id = str(proposal.get("id") or proposal.get("assertion_id") or "")
    cached_candidates = (retrieval_cache or {}).get(proposal_id)
    if cached_candidates is not None:
        raw_candidates = [dict(candidate) for candidate in cached_candidates]
    else:
        raw_candidates = retrieve(
            con,
            proposal,
            args.top_k,
            internal_pool=args.retrieve_internal_pool,
            char_similarity_limit=args.char_similarity_limit,
        )
    retrieve_elapsed = time.perf_counter() - phase_started
    timing.add_event(
        "method.retrieve",
        retrieve_elapsed,
        case_id=case_id,
        candidates=len(raw_candidates),
        cache_hit=bool(cached_candidates is not None),
    )

    phase_started = time.perf_counter()
    candidates = apply_doc_context_priors(raw_candidates, doc_priors)
    timing.add_event("method.apply_doc_context_priors", time.perf_counter() - phase_started, case_id=case_id)
    use_source_article_fallback = (
        args.source_article_fallback
        and (proposal.get("raw_source_fallback") or args.source_article_fallback_direct)
    )
    phase_started = time.perf_counter()
    fallback_items = source_article_fallback_candidates(con, proposal, candidates, doc_priors) if use_source_article_fallback else []
    timing.add_event(
        "method.source_article_fallback_candidates",
        time.perf_counter() - phase_started,
        case_id=case_id,
        fallback_items=len(fallback_items),
    )
    fallback_by_uid = {candidate["assertion_uid"]: (existing, row) for candidate, existing, row in fallback_items}
    phase_started = time.perf_counter()
    combined_candidates = candidates + [candidate for candidate, _, _ in fallback_items]
    combined_candidates.sort(
        key=lambda item: (
            retrieval_float(item, "score"),
            retrieval_float(item, "doc_prior_score"),
            retrieval_float(item, "source_similarity_score"),
        ),
        reverse=True,
    )
    timing.add_event("method.sort_combined_candidates", time.perf_counter() - phase_started, case_id=case_id, candidates=len(combined_candidates))
    seen_candidate_uids: set[str] = set()
    analyzed_candidates = 0
    for rank, candidate in enumerate(combined_candidates, 1):
        if rank > args.max_rule_rank and not candidate.get("source_article_fallback"):
            continue
        if candidate["assertion_uid"] in seen_candidate_uids:
            continue
        seen_candidate_uids.add(candidate["assertion_uid"])
        analyzed_candidates += 1
        if candidate["assertion_uid"] in fallback_by_uid:
            existing, candidate_row = fallback_by_uid[candidate["assertion_uid"]]
        else:
            phase_started = time.perf_counter()
            candidate_row = get_assertion_row(con, candidate["assertion_uid"])
            existing = row_to_assertion(candidate_row)
            timing.add_event("method.get_assertion_row", time.perf_counter() - phase_started, case_id=case_id, rank=rank)
        phase_started = time.perf_counter()
        rule_result = analyze_pair(proposal, existing, args.as_of_date)
        timing.add_event(
            "method.analyze_pair",
            time.perf_counter() - phase_started,
            case_id=case_id,
            rank=rank,
            rule_id=rule_result.get("rule_id") or "",
        )
        if rule_result.get("preliminary_verdict") != "possible_conflict":
            continue
        if (
            rule_result.get("rule_id") == "MATERIAL_TEXT_CHANGED_001"
            and source_text_has_no_material_delta(
                str(proposal.get("source_text") or ""),
                str(existing.get("source_text") or ""),
            )
        ):
            timing.add_event("method.skip_no_material_delta", 0.0, case_id=case_id, rank=rank)
            continue
        if (
            rule_result.get("rule_id") in {"COMPETENCE_TRANSFER_001", "NORM_SUBJECT_CHANGED_001"}
            and source_text_one_contains_other(
                str(proposal.get("source_text") or ""),
                str(existing.get("source_text") or ""),
            )
        ):
            timing.add_event("method.skip_contained_existing_norm", 0.0, case_id=case_id, rank=rank)
            continue
        phase_started = time.perf_counter()
        pair_model_assessment: dict[str, Any] | None = None
        if pair_model_scorer:
            try:
                pair_model_assessment = pair_model_scorer.score(proposal, existing, rule_result)
            except Exception as exc:
                pair_model_assessment = {"enabled": True, "loaded": True, "error": str(exc)}
        timing.add_event(
            "method.pair_model_score",
            time.perf_counter() - phase_started,
            case_id=case_id,
            rank=rank,
            bucket=(pair_model_assessment or {}).get("bucket") or "",
        )
        phase_started = time.perf_counter()
        sub_findings = raw_article_sub_findings(proposal, candidate_row, existing)
        timing.add_event("method.raw_article_sub_findings", time.perf_counter() - phase_started, case_id=case_id, rank=rank, count=len(sub_findings))
        phase_started = time.perf_counter()
        auto_accepted, auto_reason = auto_accept_finding(rule_result, rank)
        auto_accepted, auto_reason = adjust_auto_accept_with_retrieval(
            proposal, candidate, existing, rule_result, rank, auto_accepted, auto_reason, args, doc_priors, sub_findings
        )
        timing.add_event("method.auto_accept_adjust", time.perf_counter() - phase_started, case_id=case_id, rank=rank, auto_reason=auto_reason)
        phase_started = time.perf_counter()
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
            pair_model_assessment=pair_model_assessment,
            pair_model_promote=args.pair_model_promote,
            api_generated_auto_final=args.api_generated_auto_final,
            sub_findings=sub_findings,
        )
        timing.add_event("method.finding_from_candidate", time.perf_counter() - phase_started, case_id=case_id, rank=rank)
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
        "timing": {
            "elapsed_seconds": round(time.perf_counter() - case_started, 6),
            "retrieved_candidates": len(candidates),
            "fallback_candidates": len(fallback_items),
            "combined_candidates": len(combined_candidates),
            "analyzed_candidates": analyzed_candidates,
        },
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
    pair_model_buckets = Counter()
    conflicts_by_source = Counter()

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
                conflicts_by_source[str(finding.get("final_source") or "")] += 1
            if status == "duplicate_conflict":
                counts["duplicate_conflict_findings"] += 1
            if status == "needs_verifier":
                counts["needs_verifier_findings"] += 1
                needs_by_rule[rule_id] += 1
            pair_bucket = (finding.get("pair_model_assessment") or {}).get("bucket")
            if pair_bucket:
                pair_model_buckets[str(pair_bucket)] += 1
    return {
        "counts": dict(counts),
        "status_counts": dict(status_counts),
        "finding_status_counts": dict(finding_status_counts),
        "conflicts_by_rule": dict(conflicts_by_rule),
        "conflicts_by_source": dict(conflicts_by_source),
        "needs_verifier_by_rule": dict(needs_by_rule),
        "pair_model_buckets": dict(pair_model_buckets),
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
                    "pair_model_assessment": finding.get("pair_model_assessment") or {},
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


def proposal_article_from_assertion(assertion: dict[str, Any]) -> str:
    article = str(assertion.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(assertion.get("id") or assertion.get("assertion_id") or "")
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    match = re.search(r"_(\d+[a-zA-Z]*)_\d+(?:_dup\d+)?$", assertion_id)
    return match.group(1) if match else ""


def formal_finding_id(index: int) -> str:
    return f"FORMAL_{index:04d}"


def add_formal_finding(
    findings: list[dict[str, Any]],
    seen: set[tuple[Any, ...]],
    key: tuple[Any, ...],
    item: dict[str, Any],
) -> None:
    if key in seen:
        return
    seen.add(key)
    findings.append({"id": formal_finding_id(len(findings) + 1), **item})


def build_formal_review(
    assertions: list[dict[str, Any]],
    cases: list[dict[str, Any]],
    args: argparse.Namespace,
    proposal_text: str = "",
) -> dict[str, Any]:
    document_type = str(getattr(args, "document_type", "proposal") or "proposal")
    if document_type == "consolidated_test":
        return {
            "summary": {
                "counts": {"findings": 0, "needs_review": 0},
                "by_type": {},
                "by_severity": {},
                "document_type": document_type,
                "skipped": True,
                "skip_reason": "Formal proposal-methodology review is disabled for consolidated/existing-act test inputs.",
            },
            "findings": [],
        }
    as_of = parse_as_of_date(args.as_of_date)
    findings: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    clean_text = strip_qa_markers(proposal_text or "")
    normalized_text = normalize_light(clean_text)
    article_headers = iter_article_headers(clean_text)
    article_numbers = [str(item["article"]) for item in article_headers]

    if clean_text:
        if len(article_headers) < 2:
            add_formal_finding(
                findings,
                seen,
                ("methodology_minimum_two_articles",),
                {
                    "status": "needs_review",
                    "severity": "warning",
                    "category": "methodology_structure",
                    "type": "methodology_minimum_two_articles",
                    "methodology_article": "Član 25",
                    "reason": "Metodološka pravila propisuju da propis ne može imati manje od dva člana.",
                    "proposal_quote": short_text(clean_text),
                },
            )

        for header in article_headers:
            if header.get("has_period"):
                continue
            add_formal_finding(
                findings,
                seen,
                ("article_header_missing_period", header.get("article"), header.get("line")),
                {
                    "status": "needs_review",
                    "severity": "info",
                    "category": "methodology_structure",
                    "type": "article_header_missing_period",
                    "methodology_article": "Član 33",
                    "proposal_article": header.get("article"),
                    "line": header.get("line"),
                    "reason": "Oznaka člana treba da ima arapski broj iza kojeg se stavlja tačka.",
                    "proposal_quote": str(header.get("text") or ""),
                },
            )

        numeric_articles = [int(value) for value in article_numbers if value.isdigit()]
        if numeric_articles:
            expected = list(range(1, max(numeric_articles) + 1))
            missing = [value for value in expected if value not in numeric_articles]
            duplicates = sorted(value for value, count in Counter(numeric_articles).items() if count > 1)
            if numeric_articles and numeric_articles[0] != 1:
                add_formal_finding(
                    findings,
                    seen,
                    ("article_numbering_not_starting_at_one", numeric_articles[0]),
                    {
                        "status": "needs_review",
                        "severity": "warning",
                        "category": "methodology_structure",
                        "type": "article_numbering_not_starting_at_one",
                        "methodology_article": "Član 33",
                        "proposal_article": str(numeric_articles[0]),
                        "reason": "Članovi treba da počinju od broja jedan.",
                        "proposal_quote": ", ".join(article_numbers[:12]),
                    },
                )
            if missing:
                add_formal_finding(
                    findings,
                    seen,
                    ("article_numbering_gap", tuple(missing[:20])),
                    {
                        "status": "needs_review",
                        "severity": "warning",
                        "category": "methodology_structure",
                        "type": "article_numbering_gap",
                        "methodology_article": "Član 33",
                        "reason": "Članovi treba da idu po redosledu do poslednjeg člana u propisu.",
                        "missing_articles": missing[:50],
                        "proposal_quote": ", ".join(article_numbers[:40]),
                    },
                )
            if duplicates:
                add_formal_finding(
                    findings,
                    seen,
                    ("article_numbering_duplicate", tuple(duplicates[:20])),
                    {
                        "status": "needs_review",
                        "severity": "warning",
                        "category": "methodology_structure",
                        "type": "article_numbering_duplicate",
                        "methodology_article": "Član 33",
                        "reason": "Isti broj člana se pojavljuje više puta.",
                        "duplicate_articles": duplicates[:50],
                        "proposal_quote": ", ".join(article_numbers[:40]),
                    },
                )

        if len(article_headers) < 20 and re.search(
            r"(?im)^\s*(deo\s+\w+|glava\s+[ivxlcdm]+|[ivxlcdm]+\.\s+\S+|[0-9]+\.\s+\S+)",
            clean_text,
        ):
            add_formal_finding(
                findings,
                seen,
                ("broad_classification_under_20_articles",),
                {
                    "status": "needs_review",
                    "severity": "info",
                    "category": "methodology_structure",
                    "type": "broad_classification_under_20_articles",
                    "methodology_article": "Član 26",
                    "reason": "Propis koji sadrži manje od 20 članova, po pravilu, ne sadrži šire klasifikacione jedinice.",
                    "proposal_quote": short_text(clean_text),
                },
            )

        if "stupa na snagu" not in normalized_text and article_headers:
            add_formal_finding(
                findings,
                seen,
                ("missing_commencement_clause",),
                {
                    "status": "needs_review",
                    "severity": "warning",
                    "category": "methodology_temporal",
                    "type": "missing_commencement_clause",
                    "methodology_article": "Član 14 i Član 17",
                    "reason": "Završne odredbe treba da sadrže informaciju o tome kada propis stupa na snagu.",
                    "proposal_quote": short_text(clean_text[-1200:]),
                },
            )

        if re.search(r"\bstupa\s+na\s+snagu\s+(?:danom|narednog\s+dana|prvog\s+dana)", normalized_text):
            add_formal_finding(
                findings,
                seen,
                ("early_commencement_requires_reasoning",),
                {
                    "status": "needs_review",
                    "severity": "warning",
                    "category": "methodology_temporal",
                    "type": "early_commencement_requires_reasoning",
                    "methodology_article": "Član 67 tačka 8",
                    "reason": "Ako se predlaže stupanje na snagu pre osmog dana od objavljivanja, obrazloženje treba da sadrži razloge za to.",
                    "proposal_quote": short_text(clean_text[-1200:]),
                },
            )

        if "obrazlozenje" not in normalized_text:
            add_formal_finding(
                findings,
                seen,
                ("missing_explanatory_statement",),
                {
                    "status": "needs_review",
                    "severity": "info",
                    "category": "methodology_submission",
                    "type": "missing_explanatory_statement",
                    "methodology_article": "Član 66",
                    "reason": "Uz predlog propisa dostavlja se obrazloženje; u ulaznom tekstu nije prepoznata sekcija obrazloženja.",
                    "proposal_quote": short_text(clean_text[:1200]),
                },
            )

    for assertion in assertions:
        text = str(assertion.get("source_text") or "")
        normalized = normalize_light(text)
        if not ("primenjuje se od" in normalized or "pocinje da se primenjuje" in normalized):
            continue
        for original, parsed in iter_serbian_dates(text):
            if parsed >= as_of:
                continue
            add_formal_finding(
                findings,
                seen,
                ("effective_date_in_past", assertion.get("id"), original),
                {
                    "status": "needs_review",
                    "severity": "warning",
                    "category": "temporal_formal",
                    "type": "effective_date_in_past",
                    "methodology_article": "Član 17",
                    "proposal_assertion_id": assertion.get("id") or assertion.get("assertion_id") or "",
                    "proposal_article": proposal_article_from_assertion(assertion),
                    "date_text": original,
                    "date_iso": parsed.isoformat(),
                    "as_of_date": as_of.isoformat(),
                    "reason": "Predlog propisa sadrži početak primene koji je pre datuma analize.",
                    "proposal_quote": short_text(text),
                }
            )

    for case in cases:
        for finding in case.get("findings") or []:
            formal_reason = finding.get("final_reason")
            auto_reason = finding.get("auto_reason")
            if formal_reason not in {
                "prefix_omission_routed_to_formal_review",
                "weak_institution_marker_only",
            } and auto_reason not in {"prefix_omission_routed_to_formal_review", "weak_institution_marker_only"}:
                continue
            prefix_like = proposal_is_prefix_of_existing(
                (finding.get("evidence") or {}).get("proposal_quote") or "",
                (finding.get("evidence") or {}).get("existing_quote") or "",
            )
            if not prefix_like:
                for sub in finding.get("sub_findings") or []:
                    if proposal_is_prefix_of_existing(
                        str(sub.get("proposal_sentence") or ""),
                        str(sub.get("existing_sentence") or ""),
                    ):
                        prefix_like = True
                        break
            if not prefix_like:
                continue
            src = finding.get("existing_source") or {}
            add_formal_finding(
                findings,
                seen,
                (
                    "possible_text_omission",
                    case.get("proposal_assertion_id"),
                    src.get("doc_id"),
                    src.get("article_num"),
                ),
                {
                    "status": "needs_review",
                    "severity": "warning",
                    "category": "text_integrity",
                    "type": "possible_text_omission",
                    "methodology_article": "Član 34 i Član 35",
                    "proposal_assertion_id": case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "",
                    "proposal_article": proposal_article_for_finding(case, finding),
                    "existing_doc_id": src.get("doc_id") or "",
                    "existing_article": src.get("article_num") or "",
                    "existing_assertion_id": src.get("assertion_id") or "",
                    "reason": "Tekst predloga izgleda kao početak važeće norme, ali važeća norma ima dodatni nastavak.",
                    "proposal_quote": (finding.get("evidence") or {}).get("proposal_quote") or "",
                    "existing_quote": (finding.get("evidence") or {}).get("existing_quote") or "",
                }
            )

    counts = Counter(str(item.get("type") or "") for item in findings)
    severity_counts = Counter(str(item.get("severity") or "") for item in findings)
    return {
        "summary": {
            "counts": {
                "findings": len(findings),
                "needs_review": sum(1 for item in findings if item.get("status") == "needs_review"),
            },
            "by_type": dict(counts),
            "by_severity": dict(severity_counts),
        },
        "findings": findings,
    }


def proposal_article_for_finding(case: dict[str, Any], finding: dict[str, Any]) -> str:
    proposal = finding.get("proposal") or case.get("proposal") or {}
    article = str(proposal.get("article_num") or "").strip()
    if article:
        return article
    assertion_id = str(case.get("proposal_assertion_id") or finding.get("proposal_assertion_id") or "")
    if "_raw_article_" in assertion_id:
        return assertion_id.rsplit("_raw_article_", 1)[-1].split("_", 1)[0]
    match = re.search(r"_(\d+[a-zA-Z]*)_\d+(?:_dup\d+)?$", assertion_id)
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
    if rule.get("rule_id") == "SANCTION_CHANGED_001" or rule.get("conflict_type") == "sanction_changed":
        return ("rule", "sanction_changed")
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
        f"- document_type: `{payload.get('document_type') or 'proposal'}`",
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
    if summary.get("conflicts_by_source"):
        lines.extend(["", "## Conflicts By Source", "", "| Source | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["conflicts_by_source"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")
    if summary.get("needs_verifier_by_rule"):
        lines.extend(["", "## Needs Verifier By Rule", "", "| Rule | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["needs_verifier_by_rule"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")
    if summary.get("pair_model_buckets"):
        lines.extend(["", "## Pair Model Buckets", "", "| Bucket | Count |", "| --- | ---: |"])
        for key, value in sorted(summary["pair_model_buckets"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| {key} | {value} |")

    pair_model = payload.get("pair_model") or {}
    lines.extend(
        [
            "",
            "## Pair Model",
            "",
            f"- enabled: `{pair_model.get('enabled')}`",
            f"- loaded: `{pair_model.get('loaded')}`",
            f"- model: `{pair_model.get('model_name') or pair_model.get('model_path') or ''}`",
            f"- promote: `{pair_model.get('promote')}`",
        ]
    )
    if pair_model.get("reason"):
        lines.append(f"- reason: `{pair_model.get('reason')}`")
    if pair_model.get("thresholds"):
        thresholds = pair_model.get("thresholds") or {}
        lines.append(f"- thresholds: red `{thresholds.get('red')}`, candidate `{thresholds.get('candidate')}`, f1 `{thresholds.get('f1')}`")

    timing_payload = payload.get("timing") or {}
    timing_by_name = timing_payload.get("by_name") or {}
    if timing_by_name:
        lines.extend(["", "## Timing", "", f"- total_elapsed_seconds: `{timing_payload.get('total_elapsed_seconds')}`", ""])
        lines.extend(["| Method | Seconds | Count | Avg seconds |", "| --- | ---: | ---: | ---: |"])
        for name, values in list(timing_by_name.items())[:30]:
            lines.append(
                f"| `{name}` | {values.get('seconds')} | {values.get('count')} | {values.get('avg_seconds')} |"
            )

    formal_review = payload.get("formal_review") or {}
    formal_summary = formal_review.get("summary") or {}
    formal_findings = formal_review.get("findings") or []
    if formal_findings:
        lines.extend(["", "## Formal Review", "", "| Counter | Count |", "| --- | ---: |"])
        for key, value in (formal_summary.get("counts") or {}).items():
            lines.append(f"| {key} | {value} |")
        if formal_summary.get("by_type"):
            lines.extend(["", "### Formal Findings By Type", "", "| Type | Count |", "| --- | ---: |"])
            for key, value in sorted((formal_summary.get("by_type") or {}).items(), key=lambda item: (-item[1], item[0])):
                lines.append(f"| `{key}` | {value} |")
        lines.extend(["", "### Formal Findings", ""])
        for item in formal_findings[: args.max_md_findings]:
            lines.append(
                f"- `{item.get('severity')}` `{item.get('type')}` article `{item.get('proposal_article')}`: "
                f"{item.get('reason')}"
            )
            if item.get("methodology_article"):
                lines.append(f"  - methodology: `{item.get('methodology_article')}`")
            if item.get("date_text"):
                lines.append(f"  - date: `{item.get('date_text')}` (`{item.get('date_iso')}`)")
            if item.get("existing_doc_id"):
                lines.append(
                    f"  - source: `{item.get('existing_doc_id')}` article `{item.get('existing_article')}`"
                )
            lines.append(f"  - proposal: {short_text(item.get('proposal_quote'), 220)}")
            if item.get("existing_quote"):
                lines.append(f"  - existing: {short_text(item.get('existing_quote'), 220)}")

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
        pair_model_assessment = finding.get("pair_model_assessment") or {}
        if pair_model_assessment:
            thresholds = pair_model_assessment.get("thresholds") or {}
            if pair_model_assessment.get("score_kind") == "stack":
                lines.append(
                    "- pair_model: "
                    f"stack `{pair_model_assessment.get('stack_score')}`; "
                    f"tfidf `{pair_model_assessment.get('tfidf_score')}`; "
                    f"bert `{pair_model_assessment.get('bert_score')}`; "
                    f"bucket `{pair_model_assessment.get('bucket')}`; "
                    f"red `{thresholds.get('red')}`; candidate `{thresholds.get('candidate')}`"
                )
            else:
                lines.append(
                    "- pair_model: "
                    f"score `{pair_model_assessment.get('score')}`; "
                    f"bucket `{pair_model_assessment.get('bucket')}`; "
                    f"red `{thresholds.get('red')}`; candidate `{thresholds.get('candidate')}`"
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
    timing = TimingLog(enabled=args.timing_log, detail=args.timing_detail)
    args.timing = timing
    with timing.span("main.start", proposal_txt=str(args.proposal_txt or ""), proposal_json=str(args.proposal_json or "")):
        args.out_dir.mkdir(parents=True, exist_ok=True)
    with timing.span("main.load_env"):
        env_values = load_env_file(args.env_file)
        args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
        args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
        args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url

    with timing.span("load_or_generate_assertions"):
        proposal_json, assertions, generated = load_or_generate_assertions(args)
    if args.limit_assertions is not None:
        assertions = assertions[: args.limit_assertions]

    out_stem = slug(proposal_json.stem.replace(".assertions", ""))
    out_json = args.out_json or (args.out_dir / f"{out_stem}.conflict_report.json")
    out_md = args.out_md or (args.out_dir / f"{out_stem}.CONFLICT_REPORT.md")
    queue_json = args.out_dir / f"{out_stem}.needs_verifier_queue.json"
    retrieval_cache_file = default_retrieval_cache_file(args, out_stem)
    cache_meta = retrieval_cache_meta(args, proposal_json)
    with timing.span("main.load_retrieval_cache", file=str(retrieval_cache_file)):
        persistent_retrieval_cache = load_retrieval_cache(retrieval_cache_file, cache_meta) if args.retrieval_cache else {"meta": cache_meta, "items": {}}

    with timing.span("main.connect_db", db=str(args.db)):
        con = connect(args.db)
    with timing.span("build_doc_context_priors"):
        doc_priors, retrieval_cache = build_doc_context_priors(con, assertions, args, persistent_retrieval_cache)
    with timing.span("main.load_verifier_cache"):
        verifier_cache = load_verifier_cache(args.verifier_json)
    with timing.span("main.load_pair_model"):
        pair_model_scorer, pair_model_payload = load_pair_model_scorer(args)
    cases = []
    with timing.span("main.evaluate_assertions", count=len(assertions)):
        for idx, proposal in enumerate(assertions, 1):
            case_id = f"{proposal.get('doc_id') or 'PROPOSAL'}_{idx:04d}"
            with timing.span("evaluate_proposal_assertion", case_id=case_id, proposal_index=idx):
                cases.append(
                    evaluate_proposal_assertion(
                        con,
                        proposal,
                        idx,
                        args,
                        verifier_cache,
                        pair_model_scorer,
                        doc_priors,
                        retrieval_cache,
                    )
                )
            if idx % 25 == 0:
                print(f"Processed proposal assertions {idx}/{len(assertions)}", flush=True)

    with timing.span("deduplicate_conflicts"):
        cases = deduplicate_conflicts(cases)
    with timing.span("summarize"):
        summary = summarize(cases)
    with timing.span("main.read_proposal_text"):
        proposal_text = strip_qa_markers(read_text(args.proposal_txt)) if args.proposal_txt and args.proposal_txt.exists() else ""
    with timing.span("build_formal_review"):
        formal_review = build_formal_review(assertions, cases, args, proposal_text)
    timing_payload = timing.payload()
    payload = {
        "proposal_txt": str(args.proposal_txt or ""),
        "proposal_json": str(proposal_json),
        "document_type": args.document_type,
        "generated_assertions": generated,
        "doc_context_priors": doc_priors,
        "retrieval_cache": {
            "entries": len(retrieval_cache),
            "candidate_count": sum(len(value) for value in retrieval_cache.values()),
            "file": str(retrieval_cache_file),
            "persistent_entries": len((persistent_retrieval_cache.get("items") or {})),
        },
        "summary": summary,
        "formal_review": formal_review,
        "pair_model": pair_model_payload,
        "timing": timing_payload,
        "cases": cases,
    }
    with timing.span("write_outputs"):
        payload["timing"] = timing.payload()
        if args.retrieval_cache:
            save_retrieval_cache(retrieval_cache_file, persistent_retrieval_cache)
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
    print(f"[timing] END main.total elapsed={timing.payload()['total_elapsed_seconds']:.3f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
