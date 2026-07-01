#!/usr/bin/env python3
"""Generate LLM-assisted positive conflict pairs for human review.

This script creates "silver" positive conflict pairs in large batches. It is
meant to save API calls: the default 500-case run is split into 5 requests of
100 pairs each. Every generated row is marked as requiring human review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from generate_assertions import DEFAULT_API_URL, DEFAULT_MODEL, load_env_file, parse_model_json


DEFAULT_ENV_FILE = Path(".env")
DEFAULT_DB = Path("legal_assertions.db")
DEFAULT_OUT_DIR = Path("llm_positive_conflicts_v1")
DEFAULT_REGISTRY = Path("conflict_type_suite") / "conflict_type_registry.json"
DEFAULT_EVAL_CASES = Path("conflict_type_suite") / "conflict_type_eval_cases.jsonl"
DEFAULT_GOLD_REVIEW = Path("gold_review_data.json")
DEFAULT_MANUAL_GOLD = Path("manual_gold_conflicts.json")
DEFAULT_INSTITUTIONS = Path("phase4_approved_dictionaries") / "institutions_approved_dictionary.json"
DEFAULT_ROLES = Path("phase4_approved_dictionaries") / "roles_approved_dictionary.json"
DEFAULT_LEGAL_AREAS = Path("phase4_approved_dictionaries") / "legal_areas_approved_dictionary.json"
DEFAULT_MINISTRIES = Path("ministries_dictionary.json")

DEFAULT_DISTRIBUTION = {
    "normative": 120,
    "temporal": 80,
    "procedural": 80,
    "hierarchical": 60,
    "definitional": 60,
    "scope": 60,
    "implementation": 30,
    "interpretive": 10,
}

DEFAULT_TYPE_MINIMUMS = {
    "sanction_conflict": 8,
    "penalty_conflict": 8,
}

SYSTEM_PROMPT = """Ti si ekspert za generisanje trening podataka za pravni AI sistem.

Zadatak: napravi sintetičke, ali pravno uverljive POZITIVNE parove konflikata
između teksta predloga propisa i STVARNE važeće norme iz baze.

Dobijaš planned_cases. Svaki planned_case ima existing_anchor sa stvarnom važećom
normom. Za svaki existing_anchor generiši samo proposal_text koji je konfliktan
sa tom normom.

Vrati isključivo validan JSON objekat oblika:
{
  "pairs": [
    {
      "case_id": "",
      "label": "conflict",
      "label_strength": "llm_silver",
      "needs_human_review": true,
      "expected_category": "",
      "expected_conflict_type": "",
      "legal_area": "",
      "proposal_text": "",
      "existing_text": "",
      "existing_anchor": {
        "assertion_uid": "",
        "assertion_id": "",
        "doc_id": "",
        "article_num": "",
        "hierarchy_level": ""
      },
      "conflict_explanation": "",
      "slot_diffs": [
        {"slot": "", "proposal": "", "existing": "", "reason": ""}
      ],
      "institutions": [],
      "roles": [],
      "source_kind": "llm_generated_positive"
    }
  ]
}

Pravila:
- Generiši TAČNO onoliko parova koliko ima planiranih stavki u korisničkom zahtevu.
- Za svaku planiranu stavku napravi tačno jedan par i koristi dati case_id.
- Ne menjaj existing_text. Prepiši ga tačno iz existing_anchor.source_text.
- Ne menjaj existing_anchor identifikatore.
- Tekstovi treba da budu na srpskom jeziku, latinica, bez mojibake znakova.
- Svaki par mora biti stvaran konflikt, ne samo semantička sličnost.
- Proposal i existing treba da uređuju isti slučaj, istu materiju i istu pravnu situaciju.
- Razlika koja pravi konflikt mora biti jasno vidljiva u tekstu.
- Ne izmišljaj nazive realnih zakona, brojeve službenog glasnika ili sudske odluke.
- Dozvoljeno je koristiti generičke naslove kao "predlog propisa" i "važeći propis".
- Tekst svake strane neka bude kratak: idealno 1 do 3 rečenice.
- Variraj formulacije, pravne oblasti, institucije, rokove, uloge i normativne obrasce.
- Ne ponavljaj isti par sa minimalnim kozmetičkim izmenama.
- Ako koristiš instituciju ili rolu iz vokabulara, upotrebi je pravno smisleno.
- Za sanction_conflict ili penalty_conflict obavezno napravi jasnu razliku u
  sankciji: drugi novčani iznos, drugi raspon kazne, druga vrsta mere, ili
  zatvor/zaštitna mera umesto novčane kazne kada je pravno uverljivo.
- Ako ne možeš da napraviš dobar konflikt za anchor, napravi najbližu jasnu
  konfliktnu varijaciju iste norme, ali zadrži existing_text neizmenjen.
"""


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate batched LLM silver positive conflict pairs for review."
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--target-total", type=int, default=500)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20260701)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--eval-cases", type=Path, default=DEFAULT_EVAL_CASES)
    parser.add_argument("--gold-review", type=Path, default=DEFAULT_GOLD_REVIEW)
    parser.add_argument("--manual-gold", type=Path, default=DEFAULT_MANUAL_GOLD)
    parser.add_argument("--institutions", type=Path, default=DEFAULT_INSTITUTIONS)
    parser.add_argument("--roles", type=Path, default=DEFAULT_ROLES)
    parser.add_argument("--legal-areas", type=Path, default=DEFAULT_LEGAL_AREAS)
    parser.add_argument("--ministries", type=Path, default=DEFAULT_MINISTRIES)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--api-url", default=os.getenv("OPENAI_API_URL", DEFAULT_API_URL))
    parser.add_argument("--api-key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--max-output-tokens", type=int, default=32000)
    parser.add_argument("--temperature", type=float, default=0.75)
    parser.add_argument("--dry-run", action="store_true", help="Write plan/report without API calls.")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Reuse out-dir/generation_plan.json and existing parsed batches, then continue missing cases.",
    )
    parser.add_argument(
        "--accept-short-batches",
        action="store_true",
        help="Keep a batch even if the model returns fewer pairs than requested.",
    )
    parser.add_argument(
        "--distribution",
        default="",
        help=(
            "Optional comma list like normative=120,temporal=80. "
            "Values are scaled to --target-total when they do not sum exactly."
        ),
    )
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


def compact(value: Any, limit: int = 450) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def loads_json(value: Any, default: Any) -> Any:
    if value is None or value == "":
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(str(value))
    except json.JSONDecodeError:
        return default


def stable_digest(*parts: str, length: int = 12) -> str:
    return hashlib.sha1("||".join(parts).encode("utf-8", errors="replace")).hexdigest()[:length]


def parse_distribution(raw: str, target_total: int) -> dict[str, int]:
    if not raw.strip():
        base = dict(DEFAULT_DISTRIBUTION)
    else:
        base: dict[str, int] = {}
        for item in raw.split(","):
            if not item.strip():
                continue
            if "=" not in item:
                raise SystemExit(f"Bad --distribution item: {item}")
            key, value = item.split("=", 1)
            base[key.strip()] = int(value.strip())
    return scale_distribution(base, target_total)


def scale_distribution(base: dict[str, int], target_total: int) -> dict[str, int]:
    total = sum(base.values())
    if total <= 0:
        raise SystemExit("Distribution total must be positive.")
    if total == target_total:
        return dict(base)
    scaled: dict[str, int] = {}
    fractions: list[tuple[float, str]] = []
    for key, value in base.items():
        exact = value * target_total / total
        whole = int(exact)
        scaled[key] = whole
        fractions.append((exact - whole, key))
    remaining = target_total - sum(scaled.values())
    for _fraction, key in sorted(fractions, reverse=True)[:remaining]:
        scaled[key] += 1
    return scaled


def load_registry(path: Path) -> dict[str, list[str]]:
    data = read_json(path)
    by_category: dict[str, list[str]] = defaultdict(list)
    for type_id, meta in data.items():
        if meta.get("is_legacy"):
            continue
        if not meta.get("supported_by_suite", True):
            continue
        category = str(meta.get("category") or "")
        if not category or category == "other":
            continue
        by_category[category].append(type_id)
    for values in by_category.values():
        values.sort()
    return dict(by_category)


def approved_labels(path: Path, limit: int, rng: random.Random) -> list[str]:
    if not path.exists():
        return []
    data = read_json(path)
    rows = data.get("approved") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        return []
    entries: list[tuple[int, str]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        label = compact(row.get("canonical_label") or row.get("name"), 120)
        if not label:
            continue
        count = row.get("count")
        entries.append((int(count) if isinstance(count, int) else 0, label))
    entries.sort(key=lambda item: (-item[0], item[1]))
    selected = [label for _count, label in entries[: max(limit * 3, limit)]]
    rng.shuffle(selected)
    return selected[:limit]


def ministry_labels(path: Path) -> list[str]:
    if not path.exists():
        return []
    data = read_json(path)
    out: list[str] = []
    for row in data.get("entries", []):
        if isinstance(row, dict) and row.get("name"):
            out.append(compact(row["name"], 120))
    return out


def connect_db(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def anchor_query_for_category(category: str) -> tuple[str, tuple[Any, ...]]:
    base = """
        SELECT *
        FROM assertions
        WHERE status = 'active'
          AND length(source_text) BETWEEN 80 AND 1000
          AND source_text NOT LIKE '%ODREDBE KOJE NISU UNETE%'
    """
    if category == "temporal":
        extra = """
          AND (
            (temporal_json LIKE '%deadline_days%' AND temporal_json NOT LIKE '%"deadline_days":null%')
            OR source_text LIKE '% dana%'
            OR source_text LIKE '% rok%'
            OR source_text LIKE '%stupa na snagu%'
            OR source_text LIKE '%primenjuje se od%'
          )
        """
    elif category == "procedural":
        extra = """
          AND (
            procedure_id <> ''
            OR source_text LIKE '%postup%'
            OR source_text LIKE '%zahtev%'
            OR source_text LIKE '%žal%'
            OR source_text LIKE '%prijav%'
            OR source_text LIKE '%registr%'
          )
        """
    elif category == "hierarchical":
        extra = """
          AND (
            hierarchy_level IN ('constitution', 'law')
            OR source_text LIKE '%Ustav%'
            OR source_text LIKE '%zakonom%'
            OR source_text LIKE '%međunarodn%'
          )
        """
    elif category == "definitional":
        extra = """
          AND (
            norm_polarity = 'definition'
            OR action_type = 'definition'
            OR source_text LIKE '%znači%'
            OR source_text LIKE '%smatra se%'
            OR source_text LIKE '%u smislu%'
          )
        """
    elif category == "scope":
        extra = """
          AND (
            territory_id <> ''
            OR source_text LIKE '%primenjuje se%'
            OR source_text LIKE '%odnosi se%'
            OR source_text LIKE '%važi za%'
            OR source_text LIKE '%teritorij%'
            OR source_text LIKE '%lica koja%'
          )
        """
    elif category == "implementation":
        extra = """
          AND (
            institution_ids_json <> '[]'
            OR sanction_json LIKE '%"exists":true%'
            OR source_text LIKE '%kazn%'
            OR source_text LIKE '%zatvor%'
            OR source_text LIKE '%prekršaj%'
            OR source_text LIKE '%nadzor%'
            OR source_text LIKE '%evidenc%'
            OR source_text LIKE '%izveštaj%'
            OR source_text LIKE '%kontrol%'
            OR source_text LIKE '%prover%'
          )
        """
    elif category == "interpretive":
        extra = """
          AND (
            source_text LIKE '%tumač%'
            OR source_text LIKE '%u smislu%'
            OR source_text LIKE '%značenje%'
            OR source_text LIKE '%podrazumeva%'
            OR norm_polarity = 'definition'
          )
        """
    else:
        extra = """
          AND (
            norm_polarity IN ('obligation', 'prohibition', 'permission', 'competence', 'sanction')
            OR action_type IN ('obligation', 'prohibition', 'permission', 'competence', 'sanction')
          )
        """
    query = base + extra + " ORDER BY doc_id, article_num, assertion_uid LIMIT ?"
    return query, (3000,)


def row_to_anchor(row: sqlite3.Row, fallback_area: str, fallback_institution: str, fallback_role: str) -> dict[str, Any]:
    filters = loads_json(row["filters_json"], {})
    slots = loads_json(row["conflict_slots_json"], {})
    temporal = loads_json(row["temporal_json"], {})
    sanction = loads_json(row["sanction_json"], {})
    conditions = loads_json(row["conditions_json"], [])
    exceptions = loads_json(row["exceptions_json"], [])
    legal_areas = filters.get("legal_areas") or []
    institutions = filters.get("institutions") or []
    subject_role = row["subject_role_id"] or ""
    institution_ids = loads_json(row["institution_ids_json"], [])
    if not isinstance(institution_ids, list):
        institution_ids = []
    return {
        "assertion_uid": row["assertion_uid"],
        "assertion_id": row["assertion_id"],
        "doc_id": row["doc_id"],
        "article_num": row["article_num"] or "",
        "hierarchy_level": row["hierarchy_level"] or "",
        "source_path": row["source_path"] or "",
        "source_text": compact(row["source_text"], 900),
        "legal_areas": legal_areas[:4] if isinstance(legal_areas, list) else [str(legal_areas)],
        "subject": {
            "text": row["subject_text"] or slots.get("subject_text") or "",
            "role_id": subject_role or "",
        },
        "action": {
            "action_type": row["action_type"] or "",
            "modality": row["modality"] or "",
            "norm_polarity": row["norm_polarity"] or "",
        },
        "object": {
            "text": row["object_text"] or slots.get("object_text") or "",
            "normalized": row["object_normalized"] or slots.get("object_normalized") or "",
        },
        "conditions": conditions if isinstance(conditions, list) else [],
        "exceptions": exceptions if isinstance(exceptions, list) else [],
        "scope": {
            "institutions": institutions[:4] if isinstance(institutions, list) else [str(institutions)],
            "institution_ids": institution_ids[:4],
            "territory": filters.get("territory") or "",
            "territory_id": row["territory_id"] or filters.get("territory_id") or "",
            "procedure": filters.get("procedure") or "",
            "procedure_id": row["procedure_id"] or filters.get("procedure_id") or "",
        },
        "temporal": temporal if isinstance(temporal, dict) else {},
        "sanction": sanction if isinstance(sanction, dict) else {},
    }


def load_anchor_pools(
    db_path: Path,
    categories: list[str],
    *,
    legal_areas: list[str],
    institutions: list[str],
    roles: list[str],
    rng: random.Random,
) -> dict[str, list[dict[str, Any]]]:
    if not db_path.exists():
        raise SystemExit(f"SQLite DB does not exist: {db_path}")
    pools: dict[str, list[dict[str, Any]]] = {}
    with connect_db(db_path) as con:
        for idx, category in enumerate(categories):
            query, params = anchor_query_for_category(category)
            rows = list(con.execute(query, params))
            rng.shuffle(rows)
            fallback_area = legal_areas[idx % len(legal_areas)] if legal_areas else ""
            fallback_institution = institutions[idx % len(institutions)] if institutions else ""
            fallback_role = roles[idx % len(roles)] if roles else ""
            anchors = [
                row_to_anchor(row, fallback_area, fallback_institution, fallback_role)
                for row in rows
                if compact(row["source_text"], 80)
            ]
            if not anchors:
                raise SystemExit(f"No anchors found for category: {category}")
            pools[category] = balanced_anchor_order(anchors, rng)
    return pools


def balanced_anchor_order(anchors: list[dict[str, Any]], rng: random.Random) -> list[dict[str, Any]]:
    by_area: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for anchor in anchors:
        areas = anchor.get("legal_areas") if isinstance(anchor.get("legal_areas"), list) else []
        key = str(areas[0]) if areas else "_unknown"
        by_area[key].append(anchor)
    groups = list(by_area.values())
    for group in groups:
        rng.shuffle(group)
    rng.shuffle(groups)
    ordered: list[dict[str, Any]] = []
    while groups:
        next_groups: list[list[dict[str, Any]]] = []
        for group in groups:
            if group:
                ordered.append(group.pop())
            if group:
                next_groups.append(group)
        groups = next_groups
    return ordered


def load_eval_examples(path: Path) -> dict[str, list[dict[str, str]]]:
    examples: dict[str, list[dict[str, str]]] = defaultdict(list)
    if not path.exists():
        return {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        category = str(row.get("expected_category") or "")
        if not category:
            continue
        examples[category].append(
            {
                "category": category,
                "conflict_type": str(row.get("expected_conflict_type") or ""),
                "proposal_text": compact(row.get("proposal_text"), 280),
                "existing_text": compact(row.get("existing_text"), 280),
                "reason": compact(row.get("gold_reason"), 180),
            }
        )
    return dict(examples)


def conflict_type_to_category(registry_by_category: dict[str, list[str]]) -> dict[str, str]:
    out: dict[str, str] = {}
    for category, type_ids in registry_by_category.items():
        for type_id in type_ids:
            out[type_id] = category
    return out


def infer_category(conflict_type: str) -> str:
    lower = conflict_type.lower()
    if any(x in lower for x in ("deadline", "temporal", "date", "period", "rok")):
        return "temporal"
    if any(x in lower for x in ("definition", "definic", "meaning")):
        return "definitional"
    if any(x in lower for x in ("procedure", "postup", "appeal", "registration")):
        return "procedural"
    if any(x in lower for x in ("scope", "territory", "personal", "material")):
        return "scope"
    if any(x in lower for x in ("hierarchy", "constitutional", "superior")):
        return "hierarchical"
    if any(x in lower for x in ("institution", "competence", "enforcement", "monitoring")):
        return "implementation"
    return "normative"


def load_manual_examples(
    path: Path,
    manual_gold_path: Path,
    registry_by_category: dict[str, list[str]],
) -> dict[str, list[dict[str, str]]]:
    examples: dict[str, list[dict[str, str]]] = defaultdict(list)
    if not path.exists():
        return {}
    data = read_json(path)
    confirmed_keys = load_confirmed_gold_keys(manual_gold_path)
    type_category = conflict_type_to_category(registry_by_category)
    for doc in data.get("documents", []):
        doc_id = str(doc.get("doc_id") or "")
        for conflict in doc.get("conflicts", []):
            if not isinstance(conflict, dict):
                continue
            key = (
                doc_id,
                str(conflict.get("proposal_article") or ""),
                str(conflict.get("existing_doc_id") or ""),
                str(conflict.get("existing_article") or ""),
                str(conflict.get("conflict_type") or ""),
            )
            if confirmed_keys and key not in confirmed_keys:
                continue
            proposal = compact(conflict.get("proposal_quote"), 320)
            existing = compact(conflict.get("existing_quote"), 320)
            if not proposal or not existing:
                continue
            conflict_type = str(conflict.get("conflict_type") or "")
            category = type_category.get(conflict_type) or infer_category(conflict_type)
            examples[category].append(
                {
                    "category": category,
                    "conflict_type": conflict_type,
                    "proposal_text": proposal,
                    "existing_text": existing,
                    "reason": compact(conflict.get("reason") or conflict.get("rule_id"), 180),
                    "source_doc": doc_id,
                }
            )
    return dict(examples)


def load_confirmed_gold_keys(path: Path) -> set[tuple[str, str, str, str, str]]:
    if not path.exists():
        return set()
    data = read_json(path)
    keys: set[tuple[str, str, str, str, str]] = set()
    for doc in data.get("documents", []):
        doc_id = str(doc.get("doc_id") or "")
        for conflict in doc.get("expected_conflicts", []):
            if not isinstance(conflict, dict):
                continue
            status = str(conflict.get("review_status") or "")
            if status and status not in {"confirmed", "manual_expected", "candidate_from_current_report"}:
                continue
            keys.add(
                (
                    doc_id,
                    str(conflict.get("proposal_article") or ""),
                    str(conflict.get("existing_doc_id") or ""),
                    str(conflict.get("existing_article") or ""),
                    str(conflict.get("conflict_type") or ""),
                )
            )
    return keys


def choose_examples(
    category: str,
    manual_examples: dict[str, list[dict[str, str]]],
    eval_examples: dict[str, list[dict[str, str]]],
    rng: random.Random,
    limit: int = 8,
) -> list[dict[str, str]]:
    pool = list(manual_examples.get(category, [])) + list(eval_examples.get(category, []))
    if len(pool) < limit:
        for other_category, rows in manual_examples.items():
            if other_category != category:
                pool.extend(rows[:2])
        for other_category, rows in eval_examples.items():
            if other_category != category:
                pool.extend(rows[:1])
    rng.shuffle(pool)
    return pool[:limit]


def make_generation_plan(
    *,
    distribution: dict[str, int],
    registry_by_category: dict[str, list[str]],
    legal_areas: list[str],
    institutions: list[str],
    roles: list[str],
    anchor_pools: dict[str, list[dict[str, Any]]],
    rng: random.Random,
) -> list[dict[str, Any]]:
    if not legal_areas:
        legal_areas = ["upravno pravo", "privredno pravo", "javne finansije", "zdravstvo"]
    if not institutions:
        institutions = ["Ministarstvo finansija", "Ministarstvo pravde", "Vlada Republike Srbije"]
    if not roles:
        roles = ["obveznik", "nadležni organ", "podnosilac zahteva", "inspektor"]

    plan: list[dict[str, Any]] = []
    area_offset = rng.randrange(len(legal_areas))
    inst_offset = rng.randrange(len(institutions))
    role_offset = rng.randrange(len(roles))
    anchor_offsets = {category: rng.randrange(len(anchors)) for category, anchors in anchor_pools.items()}
    area_usage: Counter[str] = Counter()
    used_anchor_uids: set[str] = set()
    area_soft_cap = max(15, sum(distribution.values()) // 30)
    index = 1
    for category, count in distribution.items():
        type_ids = registry_by_category.get(category)
        if not type_ids:
            raise SystemExit(f"No conflict types found for category: {category}")
        type_sequence = conflict_type_sequence(type_ids, count)
        anchors = anchor_pools.get(category) or []
        if not anchors:
            raise SystemExit(f"No anchors available for category: {category}")
        for local_idx in range(count):
            type_id = type_sequence[local_idx]
            start_pos = (anchor_offsets[category] + local_idx) % len(anchors)
            anchor = choose_anchor_for_type(
                anchors=anchors,
                start_pos=start_pos,
                category=category,
                type_id=type_id,
                used_anchor_uids=used_anchor_uids,
                area_usage=area_usage,
                area_soft_cap=area_soft_cap,
            )
            anchor_areas = anchor.get("legal_areas") if isinstance(anchor.get("legal_areas"), list) else []
            legal_area = (
                str(anchor_areas[0])
                if anchor_areas
                else legal_areas[(area_offset + index * 3 + local_idx) % len(legal_areas)]
            )
            used_anchor_uids.add(str(anchor.get("assertion_uid") or ""))
            area_usage[legal_area] += 1
            anchor_institutions = anchor.get("scope", {}).get("institutions") if isinstance(anchor.get("scope"), dict) else []
            institution = (
                str(anchor_institutions[0])
                if anchor_institutions
                else institutions[(inst_offset + index * 5 + local_idx) % len(institutions)]
            )
            anchor_role = anchor.get("subject", {}).get("role_id") if isinstance(anchor.get("subject"), dict) else ""
            role = str(anchor_role or roles[(role_offset + index * 7 + local_idx) % len(roles)])
            plan.append(
                {
                    "case_id": f"LLMPOS_{index:04d}_{category}_{type_id}",
                    "expected_category": category,
                    "expected_conflict_type": type_id,
                    "legal_area": legal_area,
                    "suggested_institution": institution,
                    "suggested_role": role,
                    "existing_anchor": anchor,
                }
            )
            index += 1
    rng.shuffle(plan)
    for index, item in enumerate(plan, 1):
        item["sequence"] = index
    return plan


def conflict_type_sequence(type_ids: list[str], count: int) -> list[str]:
    sequence: list[str] = []
    remaining_types = list(type_ids)
    for type_id, minimum in DEFAULT_TYPE_MINIMUMS.items():
        if type_id not in type_ids:
            continue
        take = min(minimum, count - len(sequence))
        sequence.extend([type_id] * take)
        if type_id in remaining_types:
            remaining_types.remove(type_id)
    if not remaining_types:
        remaining_types = list(type_ids)
    idx = 0
    while len(sequence) < count:
        sequence.append(remaining_types[idx % len(remaining_types)])
        idx += 1
    return sequence[:count]


def choose_anchor_for_type(
    *,
    anchors: list[dict[str, Any]],
    start_pos: int,
    category: str,
    type_id: str,
    used_anchor_uids: set[str],
    area_usage: Counter[str],
    area_soft_cap: int,
) -> dict[str, Any]:
    scan_limit = min(len(anchors), 900)
    passes = [
        {"require_type": True, "respect_area_cap": True, "require_unused": True},
        {"require_type": True, "respect_area_cap": False, "require_unused": True},
        {"require_type": False, "respect_area_cap": True, "require_unused": True},
        {"require_type": False, "respect_area_cap": False, "require_unused": True},
        {"require_type": False, "respect_area_cap": False, "require_unused": False},
    ]
    for rules in passes:
        for step in range(scan_limit):
            candidate = anchors[(start_pos + step) % len(anchors)]
            candidate_uid = str(candidate.get("assertion_uid") or "")
            if rules["require_unused"] and candidate_uid in used_anchor_uids:
                continue
            candidate_area = anchor_primary_area(candidate)
            if rules["respect_area_cap"] and area_usage[candidate_area] >= area_soft_cap:
                continue
            if rules["require_type"] and not anchor_matches_conflict_type(candidate, category, type_id):
                continue
            return candidate
    return anchors[start_pos]


def anchor_primary_area(anchor: dict[str, Any]) -> str:
    areas = anchor.get("legal_areas") if isinstance(anchor.get("legal_areas"), list) else []
    return str(areas[0]) if areas else "_unknown"


def anchor_text(anchor: dict[str, Any]) -> str:
    return compact(anchor.get("source_text"), 2000).lower()


def has_explicit_duration(text: str) -> bool:
    return bool(
        re.search(
            r"\b\d{1,4}\s*(?:dan|dana|danu|mesec|meseca|meseci|godin|godina|čas|časa|sati)\b",
            text,
            flags=re.IGNORECASE,
        )
    )


def anchor_matches_conflict_type(anchor: dict[str, Any], category: str, type_id: str) -> bool:
    text = anchor_text(anchor)
    temporal = anchor.get("temporal") if isinstance(anchor.get("temporal"), dict) else {}
    deadline_days = temporal.get("deadline_days")
    explicit_deadline = isinstance(deadline_days, int) or has_explicit_duration(text)
    lower_type = type_id.lower()

    if category == "temporal":
        effective_context = any(
            marker in text for marker in ("stupa na snagu", "primenjuje se od", "počinje da se primenjuje")
        )
        deadline_context = any(
            marker in text
            for marker in (
                "u roku",
                "najkasnije",
                "pre isteka",
                "od dana prijema",
                "od dana podnošenja",
                "podnosi",
                "dostavlja",
                "dužan je da",
            )
        )
        if "deadline" in lower_type:
            return explicit_deadline and deadline_context and not effective_context
        if "grace" in lower_type or "transitional_period" in lower_type:
            transition_context = any(
                marker in text
                for marker in ("usklađ", "prelaz", "u roku", "po isteku", "odlaže", "odložena")
            )
            return explicit_deadline and transition_context and not (effective_context and not transition_context)
        if "effective_date" in lower_type or "retroactive" in lower_type:
            return effective_context
        if "expiration" in lower_type or "renewal" in lower_type:
            return any(marker in text for marker in ("važi do", "prestaje", "istekom", "do isteka", "pre isteka", "obnavlja"))
        if "suspension" in lower_type:
            return any(marker in text for marker in ("obustav", "prekid", "suspen", "privremeno prestaje"))
        if "statute" in lower_type or "limitations" in lower_type:
            return explicit_deadline or any(marker in text for marker in ("zastare", "zastarel", "istekom"))
        if "reporting_frequency" in lower_type:
            return explicit_deadline or any(marker in text for marker in ("mesečno", "godišnje", "kvartalno", "polugodišnje"))
        return explicit_deadline or bool(temporal.get("deadline_text") or temporal.get("effective_date"))

    if category == "definitional":
        return any(marker in text for marker in ("znači", "smatra se", "podrazumeva", "u smislu", "definic"))
    if category == "procedural":
        return any(marker in text for marker in ("postup", "zahtev", "žalb", "prijav", "registr", "odobren"))
    if category == "scope":
        return any(marker in text for marker in ("primenjuje se", "odnosi se", "važi za", "teritorij", "lica koja"))
    if category == "implementation":
        if "sanction" in lower_type or "penalty" in lower_type:
            sanction = anchor.get("sanction") if isinstance(anchor.get("sanction"), dict) else {}
            return bool(sanction.get("exists")) or any(
                marker in text for marker in ("kazn", "zatvor", "prekršaj", "novčanom kaznom", "zaštitna mera")
            )
        return any(marker in text for marker in ("nadzor", "evidenc", "izveštaj", "kontrol", "prover", "dužan je da vodi"))
    if category == "hierarchical":
        return str(anchor.get("hierarchy_level") or "") in {"constitution", "law"} or any(
            marker in text for marker in ("ustav", "zakon", "međunarodn")
        )
    return True


def chunks(items: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    return [items[pos : pos + size] for pos in range(0, len(items), size)]


def nonempty_dict(value: dict[str, Any]) -> dict[str, Any]:
    return {
        key: item
        for key, item in value.items()
        if item not in ("", None, [], {}) and not (isinstance(item, dict) and not item)
    }


def prompt_case_view(item: dict[str, Any]) -> dict[str, Any]:
    anchor = item.get("existing_anchor") if isinstance(item.get("existing_anchor"), dict) else {}
    scope = anchor.get("scope") if isinstance(anchor.get("scope"), dict) else {}
    temporal = anchor.get("temporal") if isinstance(anchor.get("temporal"), dict) else {}
    sanction = anchor.get("sanction") if isinstance(anchor.get("sanction"), dict) else {}
    subject = anchor.get("subject") if isinstance(anchor.get("subject"), dict) else {}
    action = anchor.get("action") if isinstance(anchor.get("action"), dict) else {}
    obj = anchor.get("object") if isinstance(anchor.get("object"), dict) else {}
    legal_areas = anchor.get("legal_areas") if isinstance(anchor.get("legal_areas"), list) else []
    conditions = anchor.get("conditions") if isinstance(anchor.get("conditions"), list) else []
    exceptions = anchor.get("exceptions") if isinstance(anchor.get("exceptions"), list) else []
    return {
        "case_id": item["case_id"],
        "expected_category": item["expected_category"],
        "expected_conflict_type": item["expected_conflict_type"],
        "legal_area": item["legal_area"],
        "suggested_institution": item["suggested_institution"],
        "suggested_role": item["suggested_role"],
        "existing_anchor": nonempty_dict(
            {
                "assertion_uid": anchor.get("assertion_uid") or "",
                "assertion_id": anchor.get("assertion_id") or "",
                "doc_id": anchor.get("doc_id") or "",
                "article_num": anchor.get("article_num") or "",
                "hierarchy_level": anchor.get("hierarchy_level") or "",
                "source_text": compact(anchor.get("source_text"), 650),
                "legal_areas": legal_areas[:2],
                "subject": nonempty_dict(
                    {
                        "text": compact(subject.get("text"), 180),
                        "role_id": subject.get("role_id") or "",
                    }
                ),
                "action": nonempty_dict(action),
                "object": nonempty_dict(
                    {
                        "text": compact(obj.get("text"), 240),
                        "normalized": compact(obj.get("normalized"), 180),
                    }
                ),
                "conditions": [compact(value, 180) for value in conditions[:2]],
                "exceptions": [compact(value, 180) for value in exceptions[:2]],
                "scope": nonempty_dict(
                    {
                        "institutions": scope.get("institutions", [])[:3]
                        if isinstance(scope.get("institutions"), list)
                        else [],
                        "territory": scope.get("territory") or "",
                        "procedure": scope.get("procedure") or "",
                    }
                ),
                "temporal": nonempty_dict(temporal),
                "sanction": nonempty_dict(sanction) if sanction.get("exists") else {},
            }
        ),
    }


def build_user_message(
    *,
    batch: list[dict[str, Any]],
    batch_index: int,
    total_batches: int,
    manual_examples: dict[str, list[dict[str, str]]],
    eval_examples: dict[str, list[dict[str, str]]],
    rng: random.Random,
) -> str:
    categories = sorted({str(item["expected_category"]) for item in batch})
    examples: dict[str, list[dict[str, str]]] = {
        category: choose_examples(category, manual_examples, eval_examples, rng, limit=5) for category in categories
    }
    payload = {
        "batch_index": batch_index,
        "total_batches": total_batches,
        "requested_count": len(batch),
        "planned_cases": [prompt_case_view(item) for item in batch],
        "style_and_quality_examples": examples,
        "requirements": [
            "Use every planned case exactly once.",
            "Keep expected_category and expected_conflict_type exactly as provided.",
            "Keep existing_text exactly equal to planned_cases[i].existing_anchor.source_text.",
            "Do not invent or alter existing_anchor identifiers.",
            "Make the conflict legally direct and visible through slot_diffs.",
            "Generate only proposal_text; the existing side is the supplied anchor.",
            "Vary legal areas; do not make all examples about the same institution or role.",
            "Every row must have label='conflict', label_strength='llm_silver', needs_human_review=true.",
            "Return only JSON; no markdown fences, no prose outside JSON.",
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def call_openai(
    *,
    api_key: str,
    api_url: str,
    model: str,
    system_prompt: str,
    user_message: str,
    timeout: int,
    max_output_tokens: int,
    temperature: float,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "max_output_tokens": max_output_tokens,
        "temperature": temperature,
    }
    request = urllib.request.Request(
        api_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {error_body[:2000]}") from exc
    data = json.loads(body)
    if isinstance(data.get("output_text"), str):
        return data["output_text"]
    chunks_out: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if isinstance(text, str):
                chunks_out.append(text)
    if chunks_out:
        return "\n".join(chunks_out)
    raise RuntimeError(f"Could not find response text in API response: {body[:1000]}")


def extract_pairs(parsed: Any) -> list[dict[str, Any]]:
    if isinstance(parsed, list):
        pairs = parsed
    elif isinstance(parsed, dict) and isinstance(parsed.get("pairs"), list):
        pairs = parsed["pairs"]
    else:
        raise ValueError("Response JSON must be a list or an object with a 'pairs' list.")
    out: list[dict[str, Any]] = []
    for item in pairs:
        if isinstance(item, dict):
            out.append(item)
    return out


def normalize_pair(row: dict[str, Any], planned: dict[str, Any], batch_index: int) -> dict[str, Any]:
    row = dict(row)
    anchor = planned.get("existing_anchor") if isinstance(planned.get("existing_anchor"), dict) else {}
    row["case_id"] = str(row.get("case_id") or planned["case_id"])
    row["label"] = "conflict"
    row["label_strength"] = "llm_silver"
    row["needs_human_review"] = True
    row["expected_category"] = str(row.get("expected_category") or planned["expected_category"])
    row["expected_conflict_type"] = str(row.get("expected_conflict_type") or planned["expected_conflict_type"])
    row["legal_area"] = str(row.get("legal_area") or planned["legal_area"])
    row["proposal_text"] = compact(row.get("proposal_text"), 1200)
    row["existing_text"] = str(anchor.get("source_text") or compact(row.get("existing_text"), 1200))
    row["existing_anchor"] = {
        "assertion_uid": str(anchor.get("assertion_uid") or ""),
        "assertion_id": str(anchor.get("assertion_id") or ""),
        "doc_id": str(anchor.get("doc_id") or ""),
        "article_num": str(anchor.get("article_num") or ""),
        "hierarchy_level": str(anchor.get("hierarchy_level") or ""),
        "source_path": str(anchor.get("source_path") or ""),
    }
    row["conflict_explanation"] = compact(row.get("conflict_explanation"), 800)
    row["source_kind"] = "llm_generated_positive"
    row["batch_index"] = batch_index
    row["generation_plan"] = planned
    row["human_review"] = {"verdict": "unreviewed", "note": ""}
    if not isinstance(row.get("slot_diffs"), list):
        row["slot_diffs"] = []
    if not isinstance(row.get("institutions"), list):
        value = row.get("institutions")
        row["institutions"] = [str(value)] if value else []
    if not isinstance(row.get("roles"), list):
        value = row.get("roles")
        row["roles"] = [str(value)] if value else []
    row["id"] = "llmpos_" + stable_digest(
        row["case_id"],
        row["proposal_text"],
        row["existing_text"],
    )
    return row


def validate_batch(
    pairs: list[dict[str, Any]],
    batch: list[dict[str, Any]],
    batch_index: int,
    *,
    accept_short: bool,
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    by_case = {str(item.get("case_id") or ""): item for item in pairs}
    normalized: list[dict[str, Any]] = []
    used_case_ids: set[str] = set()

    for pos, planned in enumerate(batch):
        case_id = str(planned["case_id"])
        row = by_case.get(case_id)
        if row is None and pos < len(pairs):
            row = pairs[pos]
            warnings.append(f"batch {batch_index}: positional fallback for {case_id}")
        if row is None:
            warnings.append(f"batch {batch_index}: missing {case_id}")
            continue
        normalized_row = normalize_pair(row, planned, batch_index)
        used_case_ids.add(case_id)
        if normalized_row["expected_category"] != planned["expected_category"]:
            warnings.append(f"batch {batch_index}: category corrected for {case_id}")
            normalized_row["expected_category"] = planned["expected_category"]
        if normalized_row["expected_conflict_type"] != planned["expected_conflict_type"]:
            warnings.append(f"batch {batch_index}: conflict_type corrected for {case_id}")
            normalized_row["expected_conflict_type"] = planned["expected_conflict_type"]
        if not normalized_row["proposal_text"] or not normalized_row["existing_text"]:
            warnings.append(f"batch {batch_index}: empty text for {case_id}")
        normalized.append(normalized_row)

    extra = [str(item.get("case_id") or "") for item in pairs if str(item.get("case_id") or "") not in used_case_ids]
    if extra:
        warnings.append(f"batch {batch_index}: ignored {len(extra)} extra rows")
    if len(normalized) != len(batch) and not accept_short:
        raise ValueError(f"Batch {batch_index} returned {len(normalized)}/{len(batch)} usable rows.")
    return normalized, warnings


def generate_batch(
    *,
    batch: list[dict[str, Any]],
    batch_index: int,
    total_batches: int,
    args: argparse.Namespace,
    manual_examples: dict[str, list[dict[str, str]]],
    eval_examples: dict[str, list[dict[str, str]]],
    rng: random.Random,
) -> tuple[list[dict[str, Any]], list[str]]:
    batch_dir = args.out_dir / "batches"
    user_message = build_user_message(
        batch=batch,
        batch_index=batch_index,
        total_batches=total_batches,
        manual_examples=manual_examples,
        eval_examples=eval_examples,
        rng=rng,
    )
    request_path = batch_dir / f"batch_{batch_index:03d}.request.json"
    write_json(
        request_path,
        {
            "system_prompt": SYSTEM_PROMPT,
            "user_message": json.loads(user_message),
            "model": args.model,
            "max_output_tokens": args.max_output_tokens,
            "temperature": args.temperature,
        },
    )

    last_error: BaseException | None = None
    for attempt in range(1, args.max_retries + 1):
        try:
            raw = call_openai(
                api_key=args.api_key,
                api_url=args.api_url,
                model=args.model,
                system_prompt=SYSTEM_PROMPT,
                user_message=user_message,
                timeout=args.timeout,
                max_output_tokens=args.max_output_tokens,
                temperature=args.temperature,
            )
            raw_path = batch_dir / f"batch_{batch_index:03d}.raw.txt"
            raw_path.write_text(raw, encoding="utf-8")
            parsed = parse_model_json(raw)
            pairs = extract_pairs(parsed)
            normalized, warnings = validate_batch(
                pairs,
                batch,
                batch_index,
                accept_short=args.accept_short_batches,
            )
            write_json(batch_dir / f"batch_{batch_index:03d}.parsed.json", {"pairs": normalized})
            return normalized, warnings
        except Exception as exc:  # noqa: BLE001 - CLI tool should capture any batch failure.
            last_error = exc
            error_path = batch_dir / f"batch_{batch_index:03d}.attempt_{attempt}.error.txt"
            error_path.write_text(str(exc), encoding="utf-8")
            if attempt < args.max_retries:
                time.sleep(min(60, 2**attempt))
    raise RuntimeError(f"Batch {batch_index} failed after {args.max_retries} attempts: {last_error}")


def load_existing_generated_rows(out_dir: Path) -> tuple[list[dict[str, Any]], set[str], int]:
    rows: list[dict[str, Any]] = []
    seen_case_ids: set[str] = set()
    max_batch_index = 0
    batch_dir = out_dir / "batches"
    for path in sorted(batch_dir.glob("batch_*.parsed.json")):
        match = re.search(r"batch_(\d+)\.parsed\.json$", path.name)
        if match:
            max_batch_index = max(max_batch_index, int(match.group(1)))
        data = read_json(path)
        for row in data.get("pairs", []):
            if not isinstance(row, dict):
                continue
            case_id = str(row.get("case_id") or "")
            if case_id in seen_case_ids:
                continue
            rows.append(row)
            seen_case_ids.add(case_id)
    return rows, seen_case_ids, max_batch_index


def write_dry_run_requests(
    *,
    batches: list[list[dict[str, Any]]],
    args: argparse.Namespace,
    manual_examples: dict[str, list[dict[str, str]]],
    eval_examples: dict[str, list[dict[str, str]]],
    rng: random.Random,
) -> None:
    batch_dir = args.out_dir / "batches"
    for batch_index, batch in enumerate(batches, 1):
        user_message = build_user_message(
            batch=batch,
            batch_index=batch_index,
            total_batches=len(batches),
            manual_examples=manual_examples,
            eval_examples=eval_examples,
            rng=rng,
        )
        write_json(
            batch_dir / f"batch_{batch_index:03d}.request.json",
            {
                "system_prompt": SYSTEM_PROMPT,
                "user_message": json.loads(user_message),
                "model": args.model,
                "max_output_tokens": args.max_output_tokens,
                "temperature": args.temperature,
            },
        )


def split_rows(rows: list[dict[str, Any]], rng: random.Random) -> dict[str, list[dict[str, Any]]]:
    by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_type[str(row.get("expected_conflict_type") or "")].append(row)
    splits = {"train": [], "validation": [], "test": []}
    for items in by_type.values():
        rng.shuffle(items)
        n = len(items)
        train_end = int(n * 0.8)
        validation_end = int(n * 0.9)
        splits["train"].extend(items[:train_end])
        splits["validation"].extend(items[train_end:validation_end])
        splits["test"].extend(items[validation_end:])
    for items in splits.values():
        rng.shuffle(items)
    return splits


def write_report(
    *,
    out_dir: Path,
    plan: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    distribution: dict[str, int],
    warnings: list[str],
    dry_run: bool,
) -> None:
    plan_counts = Counter(item["expected_category"] for item in plan)
    plan_area_counts = Counter(item.get("legal_area") for item in plan)
    row_counts = Counter(row.get("expected_category") for row in rows)
    type_counts = Counter(row.get("expected_conflict_type") for row in rows)
    area_counts = Counter(row.get("legal_area") for row in rows)
    summary = {
        "dry_run": dry_run,
        "planned_total": len(plan),
        "generated_total": len(rows),
        "requested_distribution": distribution,
        "planned_by_category": dict(plan_counts),
        "planned_by_legal_area_top20": dict(plan_area_counts.most_common(20)),
        "generated_by_category": dict(row_counts),
        "generated_by_type": dict(type_counts),
        "generated_by_legal_area_top20": dict(area_counts.most_common(20)),
        "warnings": warnings,
    }
    write_json(out_dir / "summary.json", summary)
    lines = [
        "# LLM Positive Conflict Generation Report",
        "",
        f"- dry_run: `{dry_run}`",
        f"- planned_total: `{len(plan)}`",
        f"- generated_total: `{len(rows)}`",
        "- label: `conflict`",
        "- label_strength: `llm_silver`",
        "- review: all rows require human review",
        "",
        "## Category Distribution",
        "",
        "| Category | Planned | Generated |",
        "| --- | ---: | ---: |",
    ]
    for category in distribution:
        lines.append(f"| {category} | {plan_counts.get(category, 0)} | {row_counts.get(category, 0)} |")
    lines.extend(["", "## Planned Legal Areas", "", "| Legal area | Count |", "| --- | ---: |"])
    for legal_area, count in plan_area_counts.most_common(25):
        lines.append(f"| {legal_area} | {count} |")
    lines.extend(["", "## Top Conflict Types", "", "| Type | Count |", "| --- | ---: |"])
    for type_id, count in type_counts.most_common(25):
        lines.append(f"| {type_id} | {count} |")
    lines.extend(["", "## Top Legal Areas", "", "| Legal area | Count |", "| --- | ---: |"])
    for legal_area, count in area_counts.most_common(25):
        lines.append(f"| {legal_area} | {count} |")
    if warnings:
        lines.extend(["", "## Warnings", ""])
        for warning in warnings[:200]:
            lines.append(f"- {warning}")
    (out_dir / "LLM_POSITIVE_CONFLICT_REPORT.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.batch_size <= 0:
        print("--batch-size must be positive.", file=sys.stderr)
        return 2
    if args.target_total <= 0:
        print("--target-total must be positive.", file=sys.stderr)
        return 2
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite and not args.dry_run and not args.resume:
        print(f"Output directory is not empty. Use --overwrite: {args.out_dir}", file=sys.stderr)
        return 2

    env_values = load_env_file(args.env_file)
    args.api_key = args.api_key or env_values.get("OPENAI_API_KEY")
    args.model = os.getenv("OPENAI_MODEL") or env_values.get("OPENAI_MODEL") or args.model
    args.api_url = os.getenv("OPENAI_API_URL") or env_values.get("OPENAI_API_URL") or args.api_url
    if not args.api_key and not args.dry_run:
        print("Set OPENAI_API_KEY in .env/env or pass --api-key.", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    registry_by_category = load_registry(args.registry)
    manual_examples = load_manual_examples(args.gold_review, args.manual_gold, registry_by_category)
    eval_examples = load_eval_examples(args.eval_cases)

    if args.resume:
        plan_path = args.out_dir / "generation_plan.json"
        if not plan_path.exists():
            print(f"--resume requires existing plan: {plan_path}", file=sys.stderr)
            return 2
        plan_payload = read_json(plan_path)
        distribution = dict(plan_payload.get("distribution") or parse_distribution(args.distribution, args.target_total))
        plan = list(plan_payload.get("cases") or [])
        if not plan:
            print(f"No cases found in existing plan: {plan_path}", file=sys.stderr)
            return 2
    else:
        distribution = parse_distribution(args.distribution, args.target_total)
        legal_areas = approved_labels(args.legal_areas, limit=120, rng=rng)
        institutions = ministry_labels(args.ministries) + approved_labels(args.institutions, limit=90, rng=rng)
        roles = approved_labels(args.roles, limit=100, rng=rng)
        anchor_pools = load_anchor_pools(
            args.db,
            list(distribution.keys()),
            legal_areas=legal_areas,
            institutions=institutions,
            roles=roles,
            rng=rng,
        )

        plan = make_generation_plan(
            distribution=distribution,
            registry_by_category=registry_by_category,
            legal_areas=legal_areas,
            institutions=institutions,
            roles=roles,
            anchor_pools=anchor_pools,
            rng=rng,
        )
        write_json(args.out_dir / "generation_plan.json", {"distribution": distribution, "cases": plan})

    if args.dry_run:
        planned_batches = chunks(plan, args.batch_size)
        write_dry_run_requests(
            batches=planned_batches,
            args=args,
            manual_examples=manual_examples,
            eval_examples=eval_examples,
            rng=rng,
        )
        write_jsonl(args.out_dir / "positive_conflict_pairs.jsonl", [])
        write_report(
            out_dir=args.out_dir,
            plan=plan,
            rows=[],
            distribution=distribution,
            warnings=["dry run: no API calls executed"],
            dry_run=True,
        )
        print(f"Dry run complete. planned={len(plan)} batches={len(planned_batches)} out={args.out_dir}")
        return 0

    existing_rows, seen_case_ids, max_batch_index = load_existing_generated_rows(args.out_dir) if args.resume else ([], set(), 0)
    remaining_plan = [item for item in plan if str(item.get("case_id") or "") not in seen_case_ids]
    all_rows: list[dict[str, Any]] = list(existing_rows)
    warnings: list[str] = []
    if args.resume:
        warnings.append(f"resume: loaded {len(existing_rows)} existing rows; remaining {len(remaining_plan)}")
    batches = chunks(remaining_plan, args.batch_size)
    total_batch_count = max_batch_index + len(batches)
    for offset, batch in enumerate(batches, 1):
        batch_index = max_batch_index + offset
        print(f"Batch {batch_index}/{total_batch_count} requested={len(batch)}", flush=True)
        rows, batch_warnings = generate_batch(
            batch=batch,
            batch_index=batch_index,
            total_batches=total_batch_count,
            args=args,
            manual_examples=manual_examples,
            eval_examples=eval_examples,
            rng=rng,
        )
        all_rows.extend(rows)
        warnings.extend(batch_warnings)
        print(f"  received={len(rows)} total={len(all_rows)}", flush=True)

    seen_fingerprints: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for row in all_rows:
        fingerprint = stable_digest(row.get("proposal_text", ""), row.get("existing_text", ""), length=20)
        if fingerprint in seen_fingerprints:
            warnings.append(f"deduplicated {row.get('case_id')}")
            continue
        seen_fingerprints.add(fingerprint)
        deduped.append(row)

    write_jsonl(args.out_dir / "positive_conflict_pairs.jsonl", deduped)
    write_json(args.out_dir / "positive_conflict_pairs.review.json", {"pairs": deduped})
    splits = split_rows(deduped, rng)
    for name, rows in splits.items():
        write_jsonl(args.out_dir / f"{name}.jsonl", rows)
    write_report(
        out_dir=args.out_dir,
        plan=plan,
        rows=deduped,
        distribution=distribution,
        warnings=warnings,
        dry_run=False,
    )
    print(f"Done. generated={len(deduped)} out={args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
