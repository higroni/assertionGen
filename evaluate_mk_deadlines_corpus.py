"""Evaluate deadline retrieval and decisions across real Macedonian laws."""

from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3

from mk_conflict_analysis import (
    DEADLINE_BOUND_REASON, DEADLINE_EVENT_REASON,
    analyze_conflicts, deadline_facts, find_reference_rows,
)

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "legal_assertions_mk.db"
FIXTURES = ROOT / "demo_documents" / "MK_EVAL_ROKOVI_KORPUS.json"


@dataclass(frozen=True)
class Case:
    source: str
    edit: tuple[str, str]
    expected: str | None
    reason: str | None = None
    additional_edit: tuple[str, str] | None = None


CASES = (
    Case("civil", ("три дена", "5 дена"), "conflict"),
    Case("civil", ("три дена", "3 (три) дена"), None),
    Case("civil", ("три дена", "3 до 5 дена"), "needs_verifier", DEADLINE_BOUND_REASON),
    Case("civil", ("претседателот на судот", "секретарот на судот"), None),
    Case("prosecutor", ("осум дена", "5 дена"), "conflict"),
    Case("prosecutor", ("осум дена", "еден месец"), "needs_verifier"),
    Case("prosecutor", ("приемот на решението", "објавувањето на решението"), "needs_verifier", DEADLINE_EVENT_REASON),
    Case("judicial", ("осум дена", "осум (8) дена"), None),
    Case("judicial", ("осум дена", "10 дена"), "conflict"),
    Case("judicial", ("Советот", "Министерството за правда"), None),
    Case("appeal", ("15 дена", "30 дена"), "conflict"),
    Case("appeal", ("15 дена", "15 работни дена"), "needs_verifier"),
    Case("appeal", ("од денот на приемот", "сметано од примањето"), None),
    Case("security", ("Извештај на технички експерт\n", ""), None),
    Case("security", ("Извештај на технички експерт\n", ""), "conflict", additional_edit=("24 часа", "12 часа")),
    Case("security", ("24 часа", "1440 минути"), None),
    Case("security", ("по завршување на контролата", "по започнување на контролата"), "needs_verifier", DEADLINE_EVENT_REASON),
    Case("audit", ("пет работни дена", "7 работни дена"), "conflict"),
    Case("audit", ("пет работни дена", "5 календарски дена"), "needs_verifier"),
    Case("audit", ("Субјектот на ревизија", "Ревизорот"), None),
    Case("craft", ("пет работни дена", "2 работни дена"), "conflict"),
    Case("craft", ("добивањето на пријавата", "објавувањето на пријавата"), "needs_verifier", DEADLINE_EVENT_REASON),
    Case("qualification", ("пет дена", "10 дена"), "conflict"),
    Case("qualification", ("По приемот на привременото решение", "По доставувањето на привременото решение"), "needs_verifier", DEADLINE_EVENT_REASON),
)


def main() -> int:
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    retrieval_pass = positive_retrieval = decision_pass = 0
    positive_total = sum(case.expected is not None for case in CASES)
    with closing(sqlite3.connect(f"{DATABASE.resolve().as_uri()}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        as_of = json.loads(connection.execute("SELECT value FROM meta WHERE key='source_as_of'").fetchone()[0])[:10]
        for index, case in enumerate(CASES, start=1):
            fixture = fixtures[case.source]
            text = fixture["quote"]
            edits = (case.edit, case.additional_edit) if case.additional_edit else (case.edit,)
            for before, after in edits:
                assert text.count(before) == 1, (case.source, before)
                text = text.replace(before, after, 1)
            draft = f"ПРЕДЛОГ-ЗАКОН\n\nЧлен 1\n{text}\n"
            goal = fixture["act_id"], fixture["article_num"]
            rows = [
                row for fact in deadline_facts("1", text)
                for row in find_reference_rows(connection, fact.retrieval_context, as_of)
            ]
            matches = [(row["act_id"], row["article_num"]) for row in rows]
            found = goal in matches
            findings = [
                finding
                for case_result in analyze_conflicts(DATABASE, draft)["cases"]
                for finding in case_result["findings"]
                if finding["rule_result"]["rule_id"] == "MK_DEADLINE_001"
            ]
            target_findings = [
                finding for finding in findings
                if (finding["existing_source"]["doc_id"], finding["existing_source"]["article_num"]) == goal
            ]
            if case.expected is None:
                passed = not findings
            else:
                passed = len(target_findings) == 1 and target_findings[0]["final_status"] == case.expected
                if passed and case.reason:
                    passed = target_findings[0]["rule_result"]["reason"] == case.reason
            retrieval_pass += found
            positive_retrieval += found and case.expected is not None
            decision_pass += passed
            expected_status = case.expected or "none"
            statuses = ",".join(finding["final_status"] for finding in target_findings) or "none"
            print(f"{'OK' if passed else 'FAIL'} {index:02} {case.source} | source {found} | {expected_status} -> {statuses}")
    print(f"Decisions: {decision_pass}/{len(CASES)}. Reference retrieved: {retrieval_pass}/{len(CASES)}. "
          f"Positive references: {positive_retrieval}/{positive_total}. Laws: {len(fixtures)}.")
    return int(decision_pass != len(CASES))


if __name__ == "__main__":
    raise SystemExit(main())
