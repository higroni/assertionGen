#!/usr/bin/env python3
"""Create narrower approved/review dictionaries from Phase 4 candidates."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import validate_assertions as validator


DEFAULT_IN_DIR = Path("phase4_dictionaries")
DEFAULT_OUT_DIR = Path("phase4_approved_dictionaries")

GENERIC_LABELS = {
    "organ",
    "nadležni organ",
    "nadlezni organ",
    "ministarstvo",
    "komisija",
    "agencija",
    "fond",
    "zavod",
    "sud",
    "grad",
    "opština",
    "opstina",
    "društvo",
    "drustvo",
    "subjekt",
    "akt",
    "propis",
    "postupak",
    "lice",
}

APPROVED_ROLE_KEYS = {
    "adresat_obaveze": "ROLE_OBLIGATION_BEARER",
    "adresat_obaveza": "ROLE_OBLIGATION_BEARER",
    "obveznik": "ROLE_OBLIGATION_BEARER",
    "adresat_zabrane": "ROLE_PROHIBITION_BEARER",
    "adresat_prava": "ROLE_RIGHT_HOLDER",
    "korisnik_prava": "ROLE_RIGHT_HOLDER",
    "podnosilac_zahteva": "ROLE_APPLICANT",
    "pravno_lice": "ROLE_LEGAL_PERSON",
    "fizicko_lice": "ROLE_NATURAL_PERSON",
    "preduzetnik": "ROLE_ENTREPRENEUR",
    "poslodavac": "ROLE_EMPLOYER",
    "zaposleni": "ROLE_EMPLOYEE",
    "vlasnik": "ROLE_OWNER",
    "investitor": "ROLE_INVESTOR",
    "direktor": "ROLE_DIRECTOR",
    "upravljač": "ROLE_MANAGER",
    "upravljac": "ROLE_MANAGER",
    "osnivač": "ROLE_FOUNDER",
    "osnivac": "ROLE_FOUNDER",
}

APPROVED_PROCEDURE_HINTS = {
    "postupak",
    "nadzor",
    "upis",
    "registar",
    "javna_nabavka",
    "podnošenje",
    "podnosenje",
    "polaganje",
    "izveštavanje",
    "izvestavanje",
    "objavljivanje",
    "evidencije",
    "vođenje",
    "vodjenje",
}

APPROVED_INSTITUTION_HINTS = {
    "vlada_republike_srbije",
    "vlada",
    "republika_srbija",
    "narodna_skupstina",
    "narodna_banka_srbije",
    "poreska_uprava",
    "uprava_carina",
    "komisija_za_hartije_od_vrednosti",
    "republicka_izborna_komisija",
    "ustavni_sud",
    "vrhovni_sud",
    "upravni_sud",
    "visoki_savet_sudstva",
    "visoki_savet_tuzilastva",
    "agencija_za_privredne_registre",
}

INSTITUTION_KEYWORDS = {
    "vlada",
    "skupstina",
    "sud",
    "tuzilastvo",
    "savet",
    "uprava",
    "agencija",
    "banka",
    "fond",
    "zavod",
    "direkcija",
    "sekretarijat",
    "komora",
    "regulatorno_telo",
    "javno_preduzece",
    "jedinica_lokalne_samouprave",
    "autonomna_pokrajina",
    "sluzba",
    "organ",
}

EXACT_INSTITUTION_IDS = {
    "vlada": "INST_VLADA_REPUBLIKE_SRBIJE",
    "vlada_republike_srbije": "INST_VLADA_REPUBLIKE_SRBIJE",
    "republika_srbija": "INST_REPUBLIKA_SRBIJA",
    "narodna_skupstina": "INST_NARODNA_SKUPSTINA",
    "narodna_skupstina_republike_srbije": "INST_NARODNA_SKUPSTINA",
    "narodna_banka_srbije": "INST_NARODNA_BANKA_SRBIJE",
    "poreska_uprava": "INST_PORESKA_UPRAVA",
    "uprava_carina": "INST_UPRAVA_CARINA",
    "ustavni_sud": "INST_USTAVNI_SUD",
    "vrhovni_sud": "INST_VRHOVNI_SUD",
    "upravni_sud": "INST_UPRAVNI_SUD",
    "visoki_savet_sudstva": "INST_VISOKI_SAVET_SUDSTVA",
    "visoki_savet_tuzilastva": "INST_VISOKI_SAVET_TUZILASTVA",
    "agencija_za_privredne_registre": "INST_AGENCIJA_ZA_PRIVREDNE_REGISTRE",
    "komisija_za_hartije_od_vrednosti": "INST_KOMISIJA_ZA_HARTIJE_OD_VREDNOSTI",
    "republicka_izborna_komisija": "INST_REPUBLICKA_IZBORNA_KOMISIJA",
    "jedinica_lokalne_samouprave": "INST_JEDINICA_LOKALNE_SAMOUPRAVE",
    "jedinice_lokalne_samouprave": "INST_JEDINICA_LOKALNE_SAMOUPRAVE",
}

APPROVED_LEGAL_AREA_MIN_COUNT = 20
APPROVED_TERRITORY_MIN_COUNT = 20
APPROVED_PERSON_MIN_COUNT = 20


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Approve high-confidence Phase 4 dictionary entries.")
    parser.add_argument("--in-dir", type=Path, default=DEFAULT_IN_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def key(value: str) -> str:
    return validator.normalize_token(value or "").strip("_")


def is_generic(label: str) -> bool:
    k = key(label)
    return k in {key(v) for v in GENERIC_LABELS}


def clean_id(prefix: str, label: str) -> str:
    k = key(label).upper()
    k = re.sub(r"[^A-Z0-9]+", "_", k).strip("_")
    return f"{prefix}_{k[:80]}" if k else f"{prefix}_UNKNOWN"


def with_status(entry: dict[str, Any], status: str, reason: str, canonical_id: str | None = None) -> dict[str, Any]:
    out = {
        "canonical_id": canonical_id or entry.get("canonical_id"),
        "canonical_label": entry.get("canonical_label") or entry.get("name"),
        "canonical_key": entry.get("canonical_key") or key(str(entry.get("canonical_label") or entry.get("name") or "")),
        "count": entry.get("count"),
        "aliases": entry.get("aliases", []),
        "review_status": status,
        "review_reason": reason,
    }
    for extra in ("url", "keywords", "type"):
        if extra in entry:
            out[extra] = entry[extra]
    return out


def split_entries(entries: list[dict[str, Any]], classifier) -> dict[str, list[dict[str, Any]]]:
    approved: list[dict[str, Any]] = []
    review: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for entry in entries:
        status, reason, cid = classifier(entry)
        item = with_status(entry, status, reason, cid)
        if status == "approved":
            approved.append(item)
        elif status == "rejected":
            rejected.append(item)
        else:
            review.append(item)
    return {"approved": approved, "review": review, "rejected": rejected}


def classify_role(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    k = key(label)
    if k in APPROVED_ROLE_KEYS:
        return "approved", "known legal role", APPROVED_ROLE_KEYS[k]
    if is_generic(label):
        return "review", "generic role label", None
    if int(entry.get("count") or 0) >= 100 and any(t in k for t in ("adresat", "obveznik", "korisnik", "podnosilac")):
        return "review", "frequent role-like label", None
    return "review", "candidate role requires review", None


def classify_procedure(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    k = key(label)
    if k == "postupku":
        return "rejected", "grammatical fragment", None
    if any(h in k for h in APPROVED_PROCEDURE_HINTS) and len(k) > 8:
        return "approved", "procedure-like phrase", clean_id("PROC", label)
    return "review", "candidate procedure requires review", None


def classify_legal_area(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    count = int(entry.get("count") or 0)
    if count >= APPROVED_LEGAL_AREA_MIN_COUNT and len(key(label)) > 2:
        return "approved", "frequent legal area", clean_id("AREA", label)
    return "review", "low-frequency legal area candidate", None


def classify_person(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    count = int(entry.get("count") or 0)
    k = key(label)
    if count >= APPROVED_PERSON_MIN_COUNT and any(t in k for t in ("lice", "lica", "zaposlen", "poslodav", "korisnik", "preduzet", "gradjan", "kandidat", "banka")):
        return "approved", "frequent person/addressat class", clean_id("PERSON", label)
    return "review", "candidate person class requires review", None


def classify_territory(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    count = int(entry.get("count") or 0)
    k = key(label)
    if "republika_srbija" in k or k == "srbija":
        return "approved", "canonical state territory", "TERR_RS"
    if count >= APPROVED_TERRITORY_MIN_COUNT and len(k) > 2:
        return "review", "frequent territory candidate", clean_id("TERR", label)
    return "review", "candidate territory requires review", None


def classify_institution(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label") or entry.get("name") or "")
    k = key(label)
    if entry.get("type") == "ministry" or str(entry.get("canonical_id", "")).startswith("RS_MIN_"):
        return "approved", "seeded ministry", entry.get("canonical_id")
    if k in EXACT_INSTITUTION_IDS:
        return "approved", "known public institution", EXACT_INSTITUTION_IDS[k]
    if is_generic(label):
        return "review", "generic institution label", None
    if any(h in k for h in APPROVED_INSTITUTION_HINTS):
        return "approved", "known institution pattern", clean_id("INST", label)
    if int(entry.get("count") or 0) >= 20 and any(t in k for t in INSTITUTION_KEYWORDS):
        return "approved", "frequent exact institution-like label", clean_id("INST", label)
    return "review", "candidate institution requires review", None


def classify_sanction(entry: dict[str, Any]) -> tuple[str, str, str | None]:
    label = str(entry.get("canonical_label", ""))
    return "approved", "canonical sanction type from phase3", clean_id("SANC", label)


def build(args: argparse.Namespace) -> dict[str, Any]:
    in_dir = args.in_dir
    out_dir = args.out_dir
    generated_at = datetime.now().isoformat(timespec="seconds")
    specs = {
        "roles_dictionary.json": ("roles_approved_dictionary.json", classify_role),
        "procedures_dictionary.json": ("procedures_approved_dictionary.json", classify_procedure),
        "legal_areas_dictionary.json": ("legal_areas_approved_dictionary.json", classify_legal_area),
        "persons_dictionary.json": ("persons_approved_dictionary.json", classify_person),
        "territories_dictionary.json": ("territories_approved_dictionary.json", classify_territory),
        "sanctions_dictionary.json": ("sanctions_approved_dictionary.json", classify_sanction),
    }
    summary: dict[str, Any] = {"generated_at": generated_at, "dictionaries": {}}

    for source_name, (target_name, classifier) in specs.items():
        source = read_json(in_dir / source_name)
        split = split_entries(source.get("entries", []), classifier)
        result = {
            "generated_at": generated_at,
            "source": str(in_dir / source_name),
            "approved": split["approved"],
            "review": split["review"],
            "rejected": split["rejected"],
        }
        write_json(out_dir / target_name, result)
        summary["dictionaries"][target_name] = {k: len(v) for k, v in split.items()}

    institutions = read_json(in_dir / "institutions_dictionary.json")
    institution_entries = list(institutions.get("seeded_ministries", [])) + list(institutions.get("entries", []))
    split = split_entries(institution_entries, classify_institution)
    write_json(
        out_dir / "institutions_approved_dictionary.json",
        {
            "generated_at": generated_at,
            "source": str(in_dir / "institutions_dictionary.json"),
            "approved": split["approved"],
            "review": split["review"],
            "rejected": split["rejected"],
        },
    )
    summary["dictionaries"]["institutions_approved_dictionary.json"] = {k: len(v) for k, v in split.items()}

    write_json(out_dir / "phase4_approval_report.json", summary)
    write_markdown(out_dir / "PHASE4_APPROVAL_REPORT.md", summary)
    return summary


def write_markdown(path: Path, summary: dict[str, Any]) -> None:
    lines = ["# Phase 4 Approval Report", "", f"Generated: `{summary['generated_at']}`", ""]
    lines.append("| Dictionary | Approved | Review | Rejected |")
    lines.append("| --- | --- | --- | --- |")
    for name, counts in summary["dictionaries"].items():
        lines.append(f"| {name} | {counts.get('approved', 0)} | {counts.get('review', 0)} | {counts.get('rejected', 0)} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    summary = build(args)
    print("Done.")
    for name, counts in summary["dictionaries"].items():
        print(f"{name}: approved={counts.get('approved', 0)}, review={counts.get('review', 0)}, rejected={counts.get('rejected', 0)}")
    print(f"Output dir: {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
