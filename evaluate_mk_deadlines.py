"""Run the local deadline regression cases against the imported MK corpus."""

from pathlib import Path
import sqlite3
from contextlib import closing

from mk_conflict_analysis import (
    DEADLINE_BOUND_REASON, DEADLINE_EVENT_REASON, DEADLINE_PARAPHRASE_REASON,
    analyze_conflicts, article_sections, deadline_facts, find_reference_rows,
)
from mk_conflict_rules import conflict_kind, facts_for_quote


DB = Path("legal_assertions_mk.db")
DEMO = Path("demo_documents/MK_DEMO_01_RAZLICEN_ROK.txt")
SOURCE_ACT = "zakon-za-zastita-na-licnite-podatoci"
SOURCE_ARTICLE = "20"


def main() -> int:
    draft = DEMO.read_text(encoding="utf-8")
    reference_text = draft.replace("10 дена", "15 дена", 1)
    cases = [
        ("different number", draft, "conflict", None),
        ("identical deadline", reference_text, None, None),
        ("month in Latin", draft.replace("10 дена", "1 mesec", 1), "needs_verifier", None),
        ("written-out number", draft.replace("10 дена", "еден месец", 1), "needs_verifier", None),
        ("working days", reference_text.replace("15 дена", "15 работни дена", 1), "needs_verifier", None),
        ("same event paraphrase", reference_text.replace("од денот на поднесување", "сметано од поднесувањето", 1), None, None),
        ("receipt instead of submission", reference_text.replace("поднесување на барањето", "приемот на барањето", 1), "needs_verifier", DEADLINE_EVENT_REASON),
        ("opposite direction", reference_text.replace("од денот на поднесување", "пред поднесувањето", 1), "needs_verifier", DEADLINE_EVENT_REASON),
        ("lower instead of upper bound", reference_text.replace("во рок од 15 дена", "најмалку 15 дена", 1), "needs_verifier", DEADLINE_BOUND_REASON),
        ("equivalent upper bound", reference_text.replace("во рок од", "не подоцна од", 1), None, None),
        ("controlled synonym and changed deadline", draft.replace("исправка", "корекција", 1), "needs_verifier", DEADLINE_PARAPHRASE_REASON),
        ("controlled synonym and identical deadline", reference_text.replace("исправка", "корекција", 1), None, None),
        ("different legal action", draft.replace("исправка", "бришење", 1), None, None),
        ("conditional obligation", draft.replace("податоци.", "податоци, само ако е поднесено второ барање.", 1), None, None),
    ]

    passed = retrieved = 0
    with closing(sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        for name, text, expected, reason in cases:
            report = analyze_conflicts(DB, text)
            facts = [fact for number, _, _, body in article_sections(text) for fact in deadline_facts(number, body)]
            rows = [
                row for fact in facts
                for row in find_reference_rows(connection, fact.retrieval_context, report["corpus"]["source_as_of"][:10])
            ]
            source_retrieved = any(row["act_id"] == SOURCE_ACT and row["article_num"] == SOURCE_ARTICLE for row in rows)
            retrieved += source_retrieved
            findings = [
                finding for case in report["cases"] for finding in case["findings"]
                if finding["rule_result"]["rule_id"] == "MK_DEADLINE_001"
            ]
            exact = [item for item in findings if
                     item["existing_source"]["doc_id"] == SOURCE_ACT and item["existing_source"]["article_num"] == SOURCE_ARTICLE]
            if expected is None:
                ok = not findings
            else:
                ok = len(exact) == 1 and exact[0]["final_status"] == expected
                if ok and reason:
                    ok = exact[0]["rule_result"]["reason"] == reason
            passed += ok
            actual = ", ".join(item["final_status"] for item in findings) or "none"
            print(f"{'OK' if ok else 'FAIL'} | {name} | source retrieved: {source_retrieved} | {actual}")

    fixtures = [
        ("institution", "За постапување по барањето на субјектот на личните податоци надлежна е ",
         "Агенцијата за заштита на личните податоци.", "Агенција за заштита на личните податоци.", None),
        ("institution", "За постапување по барањето на субјектот на личните податоци надлежна е ",
         "Агенцијата за заштита на личните податоци.", "Комисијата за заштита на личните податоци.", "conflicting_jurisdiction"),
        ("condition", "Контролорот го доставува извештајот за обработката на личните податоци до надлежниот орган, ",
         "ако добие согласност.", "под услов да добие согласност.", None),
        ("condition", "Контролорот го доставува извештајот за обработката на личните податоци до надлежниот орган, ",
         "ако добие согласност.", "ако добие судско одобрение.", "contradictory_requirement"),
    ]
    field_passed = 0
    for field, prefix, left, right, expected in fixtures:
        pair = [next(fact for fact in facts_for_quote("1", prefix + value) if fact.field == field)
                for value in (left, right)]
        actual = conflict_kind(*pair)
        ok = actual == expected
        field_passed += ok
        print(f"{'OK' if ok else 'FAIL'} | {field} | {actual or 'none'}")
    print(f"Deadline decisions: {passed}/{len(cases)}. Reference retrieved: {retrieved}/{len(cases)}. "
          f"Institution and condition decisions: {field_passed}/{len(fixtures)}.")
    return int(passed != len(cases) or field_passed != len(fixtures))


if __name__ == "__main__":
    raise SystemExit(main())
