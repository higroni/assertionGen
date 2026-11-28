"""Structural checks for complete Macedonian draft proposals."""

from collections import Counter
import re


PARAGRAPH = re.compile(r"(?m)^[ \t]*\((\d+)\)[ \t]*")
ITEM = re.compile(r"(?m)^[ \t]*(\d+)\)[ \t]*")
INTERNAL_REFERENCE = re.compile(
    r"\bчлен(?:от)?[ \t]+(?P<number>\d+(?:[-‐‑–]?[а-шѓќѕјљњџa-z])?)(?!\w)"
    r"(?:(?!\bчлен(?:от)?\b)[^.;\n]){0,160}?\bод[ \t]+овој[ \t]+(?:предлог[ -])?закон\b",
    re.IGNORECASE,
)
COMMENCEMENT = re.compile(
    r"\b(?:влегува\s+во|стапува\s+(?:во|на))\s+сила\b", re.IGNORECASE,
)
DASHES = str.maketrans("‐‑–", "---")


def formal_findings(
    text: str, sections: list[tuple[str, int, int, str]], *, check_internal_references: bool = True
) -> list[dict]:
    findings: list[dict] = []

    def add(kind: str, article: str, quote: str = "", detail: str = "") -> None:
        findings.append({
            "id": f"FORMAL_{len(findings) + 1:04d}",
            "type": kind,
            "status": "needs_review",
            "proposal_article": article,
            "proposal_quote": quote,
            "detail": detail,
        })

    labels = {number.casefold().translate(DASHES) for number, *_ in sections}
    seen: set[str] = set()
    previous_number = 0
    for number, start, end, body in sections:
        header = text[start:end].splitlines()[0].strip()
        label = number.casefold().translate(DASHES)
        if label in seen:
            add("article_numbering_duplicate", number, header, number)
        seen.add(label)
        if number.isdecimal():
            current = int(number)
            if current > previous_number + 1:
                first, last = previous_number + 1, current - 1
                missing = str(first) if first == last else f"{first}–{last}"
                add("article_numbering_gap", number, header, missing)
            previous_number = max(current, previous_number)

        paragraphs = list(PARAGRAPH.finditer(body))
        previous_paragraph = 0
        for paragraph in paragraphs:
            current = int(paragraph[1])
            if current > previous_paragraph + 1:
                first, last = previous_paragraph + 1, current - 1
                missing = str(first) if first == last else f"{first}–{last}"
                quote = body[paragraph.start():].splitlines()[0].strip()
                add("paragraph_numbering_gap", number, quote, missing)
            previous_paragraph = max(current, previous_paragraph)

        boundaries = [0, *(paragraph.start() for paragraph in paragraphs if paragraph.start()), len(body)]
        for left, right in zip(boundaries, boundaries[1:]):
            block = body[left:right]
            counts = Counter(item[1] for item in ITEM.finditer(block))
            for item_number, count in counts.items():
                if count > 1:
                    quote = "\n".join(
                        block[item.start():].splitlines()[0].strip()
                        for item in ITEM.finditer(block) if item[1] == item_number
                    )
                    add("item_numbering_duplicate", number, quote, item_number)

        if check_internal_references:
            reported = set()
            for reference in INTERNAL_REFERENCE.finditer(body):
                target = reference["number"]
                normalized = target.casefold().translate(DASHES)
                if normalized not in labels and normalized not in reported:
                    add("missing_internal_article_reference", number, reference[0], target)
                    reported.add(normalized)

    if sections and not any(COMMENCEMENT.search(body) for _, _, _, body in sections):
        last_article, start, end, _ = sections[-1]
        add("missing_commencement_clause", last_article, text[start:end].strip())
    return findings
