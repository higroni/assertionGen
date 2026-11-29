"""Preserve a Word package while adding native revisions and review comments."""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import posixpath
import re
from xml.dom import Node, minidom
from zipfile import ZIP_DEFLATED, ZipFile

from mk_conflict_analysis import ARTICLE_HEADER

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
COMMENTS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
COMMENTS_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"
DOCUMENT = "word/document.xml"
DOCUMENT_RELS = "word/_rels/document.xml.rels"
AUTHOR = "AssertionGen MK"


def word_element(doc, name, **attrs):
    element = doc.createElementNS(W, f"w:{name}")
    for key, value in attrs.items():
        element.setAttributeNS(W, f"w:{key}", str(value))
    return element


def is_word(node, name):
    return node.namespaceURI == W and node.localName == name


def visible_text(node):
    parts = []
    for child in node.childNodes:
        if is_word(child, "t"):
            parts.append("".join(n.data for n in child.childNodes if n.nodeType == Node.TEXT_NODE))
        elif is_word(child, "tab"):
            parts.append("\t")
        elif is_word(child, "br") or is_word(child, "cr"):
            parts.append("\n")
        elif child.nodeType == Node.ELEMENT_NODE and not any(
            is_word(child, name) for name in ("del", "moveFrom", "p")
        ):
            parts.append(visible_text(child))
    return "".join(parts)


def extract_plain_text(source):
    with ZipFile(source) as package:
        names = [DOCUMENT]
        if "word/footnotes.xml" in package.namelist():
            names.append("word/footnotes.xml")
        lines = [
            visible_text(p).strip()
            for name in names
            for p in minidom.parseString(package.read(name)).getElementsByTagNameNS(W, "p")
        ]
    return "\n".join(line for line in lines if line)


def article_paragraphs(doc):
    article = ""
    paragraphs = []
    for p in doc.getElementsByTagNameNS(W, "p"):
        value = visible_text(p)
        if not value.strip():
            continue
        header = ARTICLE_HEADER.match(value.strip())
        if header:
            article = header["number"]
        paragraphs.append((article, p, value))
    return paragraphs


def locate(paragraphs, article, target):
    return [
        (p, match.start(), match.end())
        for number, p, value in paragraphs
        if not article or article == number
        for match in re.finditer(re.escape(target), value)
    ] if target else []


def automatic_edit(finding, paragraphs):
    # The engine must identify a single duration difference and cite both exact phrases.
    diffs = finding.get("slot_diffs") or []
    if finding.get("type") != "deadline_conflict" or len(diffs) != 1 or diffs[0].get("slot") != "deadline_text":
        return None
    before, after = diffs[0].get("proposal"), diffs[0].get("existing")
    if not before or not after or before == after:
        return None
    article = str(finding.get("proposal_article") or "")
    if not article or before not in (finding.get("proposal_quote") or "") or after not in (finding.get("existing_quote") or ""):
        return None
    matches = locate(paragraphs, article, before)
    if len(matches) != 1:
        return None
    p, start, end = matches[0]
    edit = narrow_replacement(start, end, before, after)
    if edit[0] == edit[1]:
        edit = (start, end, after)
    try:
        editable_runs(p, edit[0], edit[1])
    except ValueError:
        return None
    return p, edit


def editable_runs(p, start, end):
    offset = 0
    selected = []
    for child in p.childNodes:
        if child.nodeType != Node.ELEMENT_NODE:
            continue
        value = visible_text(child)
        stop = offset + len(value)
        if start < stop and end > offset:
            content = [node for node in child.childNodes if node.nodeType == Node.ELEMENT_NODE]
            if (not is_word(child, "r") or sum(is_word(n, "t") for n in content) != 1
                    or any(not (is_word(n, "t") or is_word(n, "rPr")) for n in content)):
                raise ValueError("Измената опфаќа Word поле, врска или претходна ревизија. Изберете обичен текст.")
            selected.append((child, value, max(0, start - offset), min(len(value), end - offset)))
        offset = stop
    if not selected:
        raise ValueError("Изворниот текст за измената не е пронајден во Word документот.")
    return selected


def text_run(doc, value, template=None, deleted=False):
    run = template.cloneNode(False) if template else word_element(doc, "r")
    if template:
        for child in template.childNodes:
            if is_word(child, "rPr"):
                run.appendChild(child.cloneNode(True))
    for i, line in enumerate(value.split("\n")):
        if i:
            run.appendChild(word_element(doc, "br"))
        text = word_element(doc, "delText" if deleted else "t")
        text.setAttributeNS("http://www.w3.org/XML/1998/namespace", "xml:space", "preserve")
        text.appendChild(doc.createTextNode(line))
        run.appendChild(text)
    return run


def apply_edit(doc, p, start, end, replacement, add_revision):
    runs = editable_runs(p, start, end)
    for index, (run, value, left, right) in enumerate(runs):
        if left:
            p.insertBefore(text_run(doc, value[:left], run), run)
        deleted = add_revision("del")
        deleted.appendChild(text_run(doc, value[left:right], run, deleted=True))
        p.insertBefore(deleted, run)
        if index == 0 and replacement:
            inserted = add_revision("ins")
            inserted.appendChild(text_run(doc, replacement, run))
            p.insertBefore(inserted, run)
        if right < len(value):
            p.insertBefore(text_run(doc, value[right:], run), run)
        p.removeChild(run)


def comments_part(package):
    types = minidom.parseString(package.read("[Content_Types].xml"))
    if DOCUMENT_RELS in package.namelist():
        rels = minidom.parseString(package.read(DOCUMENT_RELS))
    else:
        rels = minidom.parseString(f'<Relationships xmlns="{REL}"/>')
    entries = rels.getElementsByTagNameNS(REL, "Relationship")
    for rel in entries:
        if rel.getAttribute("Type") == COMMENTS_REL:
            target = rel.getAttribute("Target")
            path = posixpath.normpath(posixpath.join("word", target)).lstrip("/")
            return minidom.parseString(package.read(path)), path, {}
    path = "word/comments.xml"
    identities = {rel.getAttribute("Id") for rel in entries}
    i = 1
    while f"rId{i}" in identities:
        i += 1
    rel = rels.createElementNS(REL, "Relationship")
    for key, val in {"Id": f"rId{i}", "Type": COMMENTS_REL, "Target": "comments.xml"}.items():
        rel.setAttribute(key, val)
    rels.documentElement.appendChild(rel)
    if not any(n.getAttribute("PartName") == "/" + path for n in types.getElementsByTagNameNS(CT, "Override")):
        override = types.createElementNS(CT, "Override")
        override.setAttribute("PartName", "/" + path)
        override.setAttribute("ContentType", COMMENTS_TYPE)
        types.documentElement.appendChild(override)
    modified = {DOCUMENT_RELS: rels, "[Content_Types].xml": types}
    if path in package.namelist():
        return minidom.parseString(package.read(path)), path, modified
    return minidom.parseString(f'<w:comments xmlns:w="{W}"/>'), path, modified


def mark_run_yellow(doc, run):
    properties = next((node for node in run.childNodes if is_word(node, "rPr")), None)
    if properties is None:
        properties = word_element(doc, "rPr")
        run.insertBefore(properties, run.firstChild)
    marker = next((node for node in properties.childNodes if is_word(node, "highlight")), None)
    if marker is None:
        marker = word_element(doc, "highlight")
        later = {"u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em",
                 "lang", "eastAsianLayout", "specVanish", "oMath", "rPrChange"}
        successor = next((node for node in properties.childNodes if node.namespaceURI == W
                          and node.localName in later), None)
        properties.insertBefore(marker, successor)
    marker.setAttributeNS(W, "w:val", "yellow")


def visible_runs(parent):
    for child in parent.childNodes:
        if child.nodeType != Node.ELEMENT_NODE or any(
            is_word(child, name) for name in ("p", "del", "moveFrom")
        ):
            continue
        if is_word(child, "r"):
            yield child
        else:
            yield from visible_runs(child)


def highlight_text(doc, p, start, end):
    offset = 0
    for run in list(visible_runs(p)):
        value = visible_text(run)
        left, right = max(0, start - offset), min(len(value), end - offset)
        offset += len(value)
        if left >= right:
            continue
        content = [node for node in run.childNodes if node.nodeType == Node.ELEMENT_NODE]
        simple = sum(is_word(n, "t") for n in content) == 1 and all(
            is_word(n, "t") or is_word(n, "rPr") for n in content
        )
        if not simple or (left == 0 and right == len(value)):
            mark_run_yellow(doc, run)
            continue
        for value_part, yellow in ((value[:left], False), (value[left:right], True), (value[right:], False)):
            if value_part:
                part = text_run(doc, value_part, run)
                if yellow:
                    mark_run_yellow(doc, part)
                run.parentNode.insertBefore(part, run)
        run.parentNode.removeChild(run)


def annotation_span(paragraphs, article, quote):
    for text in (quote, *reversed(quote.splitlines())):
        matches = locate(paragraphs, article, text.strip())
        if len(matches) == 1:
            return matches[0]
    number, p, value = next((entry for entry in paragraphs if entry[0] == article), paragraphs[0])
    return p, 0, len(value)


def add_comment(doc, comments, p, identifier, timestamp, message):
    comment = word_element(comments, "comment", id=identifier, author=AUTHOR, initials="AG", date=timestamp)
    for line in message.splitlines():
        paragraph = word_element(comments, "p")
        paragraph.appendChild(text_run(comments, line))
        comment.appendChild(paragraph)
    comments.documentElement.appendChild(comment)
    start = word_element(doc, "commentRangeStart", id=identifier)
    first = next((node for node in p.childNodes if node.nodeType == Node.ELEMENT_NODE
                  and not is_word(node, "pPr")), None)
    p.insertBefore(start, first)
    p.appendChild(word_element(doc, "commentRangeEnd", id=identifier))
    run = word_element(doc, "r")
    run.appendChild(word_element(doc, "commentReference", id=identifier))
    p.appendChild(run)


def next_ids(documents):
    ids = [
        int(value)
        for doc in documents
        for node in doc.getElementsByTagName("*")
        if (value := node.getAttributeNS(W, "id")).isdecimal()
    ]
    return iter(range(max(ids, default=-1) + 1, 2**31))


def narrow_replacement(start, end, target, replacement):
    # Keep shared text outside the tracked span while showing whole changed words and numbers.
    prefix = suffix = 0
    limit = min(len(target), len(replacement))
    while prefix < limit and target[prefix] == replacement[prefix]:
        prefix += 1
    while prefix and target[prefix - 1].isalnum() and (
        (prefix < len(target) and target[prefix].isalnum())
        or (prefix < len(replacement) and replacement[prefix].isalnum())
    ):
        prefix -= 1
    while suffix < limit - prefix and target[-1 - suffix] == replacement[-1 - suffix]:
        suffix += 1
    while suffix and target[-suffix].isalnum() and (
        (suffix < len(target) and target[-suffix - 1].isalnum())
        or (suffix < len(replacement) and replacement[-suffix - 1].isalnum())
    ):
        suffix -= 1
    return start + prefix, end - suffix, replacement[prefix:len(replacement) - suffix]


def prepare_review(doc, findings, feedback, language="mk"):
    paragraphs = article_paragraphs(doc)
    if not paragraphs:
        raise ValueError("Изворниот Word документ нема текст.")
    confirmed_edits = {}
    for finding in findings:
        if feedback.get(finding["id"], {}).get("verdict") == "confirmed":
            if candidate := automatic_edit(finding, paragraphs):
                confirmed_edits[finding["id"]] = candidate

    if language == "sr":
        article_label = "Član"
        labels = {
            "confirmed": "Potvrđeno",
            "false_positive": "Odbačeno",
            "uncertain": "Dodatna provera",
        }
        manual_review = "Potrebna je ručna izmena. Iz nalaza se ne može jednoznačno odrediti novi tekst."
    else:
        article_label = "Член"
        labels = {
            "confirmed": "Потврдено",
            "false_positive": "Отфрлено",
            "uncertain": "Дополнителна проверка",
        }
        manual_review = "Потребна е рачна измена. Од наодот не може еднозначно да се утврди новиот текст."

    edits, comments = {}, []
    for finding in findings:
        decision = feedback.get(finding["id"], {})
        verdict = decision.get("verdict")
        if verdict not in labels:
            continue
        article = str(finding.get("proposal_article") or "")
        note = (decision.get("note") or "").strip()
        finding_label = finding.get("type_label") or ""
        heading = " · ".join(filter(None, (labels[verdict], f"{article_label} {article}" if article else "", finding_label)))
        quote = finding.get("proposal_quote") or ""

        if candidate := confirmed_edits.get(finding["id"]):
            p, edit = candidate
            start, end, _ = edit
            competing_edit = any(
                other_p is p and other != edit and start < other[1] and other[0] < end
                for other_p, other in confirmed_edits.values()
            )
            if not competing_edit:
                edits.setdefault(p, set()).add(edit)
                if note:
                    comments.append((p, None, f"{heading}\n{note}"))
                continue

        p, start, end = annotation_span(paragraphs, article, quote)
        reference = " · ".join(str(v) for v in (
            finding.get("existing_title"), finding.get("existing_article"), finding.get("official_url")
        ) if v)
        summary = " · ".join(v for v in (finding.get("reason"), finding.get("detail"))
                             if v and v.casefold() != finding_label.casefold())
        warning = manual_review if verdict == "confirmed" else ""
        message = "\n".join(v for v in (heading, warning, summary, quote, reference, note) if v)
        yellow = None if verdict == "false_positive" else (start, end)
        comments.append((p, yellow, message))
    return edits, comments


def reviewed_docx(source, findings, feedback, language="mk"):
    with ZipFile(BytesIO(source)) as package:
        document = minidom.parseString(package.read(DOCUMENT))
        root = document.documentElement
        if root.getAttribute("xmlns:w") != W:
            root.setAttribute("xmlns:w", W)
        edits, comments = prepare_review(document, findings, feedback, language)
        if not edits and not comments:
            return source
        parts = {DOCUMENT: document}
        if comments:
            comments_doc, path, modified = comments_part(package)
            parts.update(modified)
            parts[path] = comments_doc
        ids = next_ids(parts.values())
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

        def add_revision(kind):
            return word_element(document, kind, id=next(ids), author=AUTHOR, date=timestamp)

        for p, yellow, _ in comments:
            if yellow is not None:
                highlight_text(document, p, *yellow)
        for p, replacements in edits.items():
            for start, end, replacement in sorted(replacements, reverse=True):
                apply_edit(document, p, start, end, replacement, add_revision)
        for p, _, message in comments:
            add_comment(document, comments_doc, p, next(ids), timestamp, message)
        output = BytesIO()
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as review:
            for item in package.infolist():
                if item.filename in parts:
                    review.writestr(item, parts.pop(item.filename).toxml(encoding="utf-8"))
                else:
                    review.writestr(item, package.read(item))
            for path, xml in parts.items():
                review.writestr(path, xml.toxml(encoding="utf-8"))
        return output.getvalue()
