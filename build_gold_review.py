#!/usr/bin/env python3
"""Build a local HTML review tool for conflict and formal gold labels."""

from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from pathlib import Path
from typing import Any

from evaluate_formal_review_gold import doc_id_from_report as formal_doc_id_from_report
from evaluate_formal_review_gold import report_formal_findings
from evaluate_manual_gold import finding_key, proposal_article


DEFAULT_REPORT_ROOT = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti\results_p0fix")
DEFAULT_DOCS = ["000084k", "000215k", "000218k", "000262k", "000332k", "000505k", "000517k"]
DEFAULT_OUT_HTML = Path("gold_review.html")
DEFAULT_OUT_DATA = Path("gold_review_data.json")
DEFAULT_CONFLICT_GOLD = Path("manual_gold_conflicts.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build gold review HTML from current proposal reports.")
    parser.add_argument("--report-root", type=Path, default=DEFAULT_REPORT_ROOT)
    parser.add_argument("--docs", nargs="*", default=DEFAULT_DOCS)
    parser.add_argument("--out-html", type=Path, default=DEFAULT_OUT_HTML)
    parser.add_argument("--out-data", type=Path, default=DEFAULT_OUT_DATA)
    parser.add_argument("--conflict-gold", type=Path, default=DEFAULT_CONFLICT_GOLD)
    return parser.parse_args()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def truncate(text: str, limit: int = 4000) -> str:
    text = str(text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "..."


def conflict_item(case: dict[str, Any], finding: dict[str, Any], fallback_index: int, atomic_index: int = 1, atomic_count: int = 1) -> dict[str, Any]:
    source = finding.get("existing_source") or {}
    rule = finding.get("rule_result") or {}
    evidence = finding.get("evidence") or {}
    existing = finding.get("existing") or {}
    proposal = finding.get("proposal") or case.get("proposal") or {}
    return {
        "id": f"CONFLICT_{fallback_index:04d}" if atomic_count == 1 else f"CONFLICT_{fallback_index:04d}_{atomic_index}",
        "kind": "conflict",
        "status": "pending",
        "proposal_article": proposal_article(case, finding),
        "existing_doc_id": source.get("doc_id") or existing.get("doc_id") or "",
        "existing_article": source.get("article_num") or existing.get("article_num") or "",
        "conflict_type": rule.get("conflict_type") or "",
        "rule_id": rule.get("rule_id") or "",
        "confidence": rule.get("confidence"),
        "applicability": (rule.get("applicability") or {}).get("score"),
        "proposal_quote": truncate(evidence.get("proposal_quote") or proposal.get("source_text") or ""),
        "existing_quote": truncate(evidence.get("existing_quote") or existing.get("source_text") or ""),
        "slot_diffs": rule.get("slot_diffs") or [],
        "sub_findings": finding.get("sub_findings") or [],
        "atomic_index": atomic_index,
        "atomic_count": atomic_count,
        "source_path": source.get("source_path") or "",
    }


def load_expected_counts(gold_path: Path) -> dict[str, Counter[tuple[str, str, str, str]]]:
    if not gold_path.exists():
        return {}
    data = read_json(gold_path)
    counts_by_doc: dict[str, Counter[tuple[str, str, str, str]]] = {}
    for doc in data.get("documents") or []:
        doc_id = str(doc.get("doc_id") or "")
        counts_by_doc[doc_id] = Counter(finding_key(item) for item in doc.get("expected_conflicts") or [])
    return counts_by_doc


def load_conflicts(report_path: Path, expected_counts: Counter[tuple[str, str, str, str]] | None = None) -> list[dict[str, Any]]:
    payload = read_json(report_path)
    items = []
    index = 1
    for case in payload.get("cases") or []:
        for finding in case.get("findings") or []:
            if finding.get("final_status") != "conflict":
                continue
            source = finding.get("existing_source") or {}
            rule = finding.get("rule_result") or {}
            existing = finding.get("existing") or {}
            base_item = {
                "proposal_article": proposal_article(case, finding),
                "existing_doc_id": source.get("doc_id") or existing.get("doc_id") or "",
                "existing_article": source.get("article_num") or existing.get("article_num") or "",
                "conflict_type": rule.get("conflict_type") or "",
                "rule_id": rule.get("rule_id") or "",
            }
            expected_for_key = (expected_counts or Counter()).get(finding_key(base_item), 1)
            sub_findings = finding.get("sub_findings") or []
            atomic_count = 1
            if rule.get("rule_id") == "MATERIAL_TEXT_CHANGED_001" and len(sub_findings) > 1 and expected_for_key > 1:
                atomic_count = min(len(sub_findings), expected_for_key)
            for atomic_index in range(1, atomic_count + 1):
                items.append(conflict_item(case, finding, index, atomic_index, atomic_count))
            index += 1
    return items


def load_formal(report_path: Path) -> list[dict[str, Any]]:
    _, findings = report_formal_findings(report_path)
    items = []
    for index, item in enumerate(findings, start=1):
        items.append(
            {
                "id": item.get("id") or f"FORMAL_{index:04d}",
                "kind": "formal",
                "status": "pending",
                "proposal_article": item.get("proposal_article") or "",
                "existing_doc_id": item.get("existing_doc_id") or "",
                "existing_article": item.get("existing_article") or "",
                "type": item.get("type") or "",
                "category": item.get("category") or "",
                "severity": item.get("severity") or "",
                "methodology_article": item.get("methodology_article") or "",
                "date_iso": item.get("date_iso") or "",
                "reason": item.get("reason") or "",
                "proposal_quote": truncate(item.get("proposal_quote") or ""),
                "existing_quote": truncate(item.get("existing_quote") or ""),
            }
        )
    return items


def build_payload(args: argparse.Namespace) -> dict[str, Any]:
    documents = []
    expected_counts = load_expected_counts(args.conflict_gold)
    for doc in args.docs:
        report_path = args.report_root / f"{doc}.conflict_report.json"
        if not report_path.exists():
            raise FileNotFoundError(report_path)
        payload = read_json(report_path)
        report_doc_id = formal_doc_id_from_report(report_path, payload)
        conflicts = load_conflicts(report_path, expected_counts.get(report_doc_id))
        formal = load_formal(report_path)
        documents.append(
            {
                "doc_id": report_doc_id,
                "report_path": str(report_path),
                "proposal_txt": payload.get("proposal_txt") or "",
                "conflicts": conflicts,
                "formal": formal,
                "counts": {
                    "conflicts": len(conflicts),
                    "formal": len(formal),
                },
            }
        )
    return {
        "schema_version": 1,
        "source": str(args.report_root),
        "documents": documents,
    }


CSS = r"""
*,*::before,*::after{box-sizing:border-box}
body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#f6f7f9;color:#1f2328;font-size:14px;line-height:1.45}
.layout{display:grid;grid-template-columns:220px 1fr;min-height:100vh}
.side{background:#fff;border-right:1px solid #d8dee4;position:sticky;top:0;height:100vh;overflow:auto}
.brand{padding:14px 16px;border-bottom:1px solid #d8dee4}
.brand h1{font-size:15px;margin:0 0 4px}
.brand p{font-size:12px;color:#57606a;margin:0}
.docbtn{width:100%;display:flex;justify-content:space-between;gap:10px;border:0;border-bottom:1px solid #edf0f2;background:#fff;padding:10px 16px;text-align:left;cursor:pointer;color:#1f2328}
.docbtn:hover,.docbtn.active{background:#eef6ff}
.docbtn.active{font-weight:700;color:#0969da}
.pill{font-size:11px;font-weight:700;border-radius:999px;padding:2px 7px;background:#eaeef2;color:#57606a}
.main{min-width:0}
.top{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #d8dee4;padding:12px 20px;display:flex;justify-content:space-between;align-items:center;gap:16px}
.title{font-weight:700}
.muted{color:#57606a;font-size:12px}
.tabs{display:flex;gap:6px}
.tab{border:1px solid #d8dee4;background:#fff;border-radius:5px;padding:6px 10px;cursor:pointer;font-weight:600}
.tab.active{background:#0969da;border-color:#0969da;color:#fff}
.content{padding:18px 20px 80px}
.progress{height:6px;background:#d8dee4;border-radius:6px;margin:10px 0 18px;overflow:hidden}
.bar{height:100%;background:#1a7f37}
.item{background:#fff;border:1px solid #d8dee4;border-radius:6px;margin-bottom:12px;overflow:hidden}
.item.confirmed{border-color:#2da44e}
.item.false_positive{border-color:#cf222e}
.item.uncertain{border-color:#bf8700}
.head{display:flex;align-items:center;gap:8px;flex-wrap:wrap;background:#f6f8fa;border-bottom:1px solid #d8dee4;padding:9px 12px}
.num{font-weight:800;background:#24292f;color:#fff;border-radius:4px;padding:2px 8px}
.tag{font-size:12px;background:#eaeef2;border-radius:4px;padding:2px 7px;color:#3b434b}
.status{margin-left:auto;font-weight:800;font-size:12px;border-radius:999px;padding:3px 9px;background:#eaeef2;color:#57606a}
.status.confirmed{background:#dafbe1;color:#116329}
.status.false_positive{background:#ffebe9;color:#82071e}
.status.uncertain{background:#fff8c5;color:#7d4e00}
.body{padding:12px}
.quotes{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px}
.box{border:1px solid #d8dee4;border-radius:5px;overflow:hidden;min-width:0}
.label{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.03em;padding:5px 8px;border-bottom:1px solid #d8dee4;background:#f6f8fa}
.text{white-space:pre-wrap;word-break:break-word;padding:8px;font-size:13px;max-height:240px;overflow:auto}
.diff{display:grid;grid-template-columns:120px 1fr 1fr;gap:6px;margin-bottom:6px;font-size:12px}
.diff div{padding:6px;border-radius:4px;background:#f6f8fa;word-break:break-word}
.diff .p{background:#ffebe9}.diff .e{background:#dafbe1}
.reason{padding:8px;background:#fff8c5;border:1px solid #f0d98c;border-radius:5px;margin-bottom:10px}
.path{font-size:12px;color:#57606a;word-break:break-all;margin-bottom:10px}
.actions{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
.btn{border:0;border-radius:5px;padding:6px 11px;font-weight:700;cursor:pointer}
.ok{background:#dafbe1;color:#116329}.ok.active{background:#1a7f37;color:#fff}
.fp{background:#ffebe9;color:#82071e}.fp.active{background:#cf222e;color:#fff}
.un{background:#fff8c5;color:#7d4e00}.un.active{background:#bf8700;color:#fff}
.rs{background:#eaeef2;color:#3b434b}
textarea{width:100%;min-height:38px;resize:vertical;border:1px solid #d8dee4;border-radius:5px;padding:7px;font-family:inherit}
.add{border:2px dashed #afb8c1;background:#fff;border-radius:6px;padding:14px;margin-top:18px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:8px 0}
input,select{border:1px solid #d8dee4;border-radius:5px;padding:7px;font-family:inherit;width:100%}
.footer{position:fixed;right:0;bottom:0;left:220px;background:#fff;border-top:1px solid #d8dee4;padding:10px 20px;display:flex;gap:10px;align-items:center}
.export{background:#24292f;color:#fff;border:0;border-radius:5px;padding:8px 14px;font-weight:800;cursor:pointer}
@media(max-width:850px){.layout{grid-template-columns:1fr}.side{position:static;height:auto}.quotes,.diff,.grid{grid-template-columns:1fr}.footer{left:0}.status{margin-left:0}}
"""


JS = r"""
const payload = JSON.parse(document.getElementById("payload").textContent);
const state = {doc: 0, tab: "conflicts", verdicts: {}, comments: {}, additions: {}};
payload.documents.forEach((doc) => {
  state.verdicts[doc.doc_id] = {conflicts: {}, formal: {}};
  state.comments[doc.doc_id] = {conflicts: {}, formal: {}};
  state.additions[doc.doc_id] = {conflicts: [], formal: []};
});

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
}
function currentDoc() { return payload.documents[state.doc]; }
function itemsFor(doc, tab) { return [...doc[tab], ...state.additions[doc.doc_id][tab]]; }
function counts(doc, tab) {
  const reviewed = Object.values(state.verdicts[doc.doc_id][tab]).filter(Boolean).length + state.additions[doc.doc_id][tab].length;
  return {reviewed, total: doc[tab].length + state.additions[doc.doc_id][tab].length};
}
function overall() {
  let reviewed = 0, total = 0;
  payload.documents.forEach((doc) => ["conflicts", "formal"].forEach((tab) => {
    const c = counts(doc, tab); reviewed += c.reviewed; total += c.total;
  }));
  return {reviewed, total};
}
function renderSidebar() {
  document.getElementById("docs").innerHTML = payload.documents.map((doc, index) => {
    const c = counts(doc, "conflicts");
    const f = counts(doc, "formal");
    return `<button class="docbtn ${index === state.doc ? "active" : ""}" onclick="openDoc(${index})">
      <span>${esc(doc.doc_id)}</span><span class="pill">${c.reviewed}/${c.total} + ${f.reviewed}/${f.total}</span>
    </button>`;
  }).join("");
}
function renderTop() {
  const doc = currentDoc();
  const c = counts(doc, state.tab);
  const all = overall();
  document.getElementById("top").innerHTML = `
    <div><div class="title">${esc(doc.doc_id)} <span class="muted">${esc(doc.proposal_txt)}</span></div>
    <div class="muted">Ukupno pregledano ${all.reviewed}/${all.total}; ovaj tab ${c.reviewed}/${c.total}</div></div>
    <div class="tabs">
      <button class="tab ${state.tab === "conflicts" ? "active" : ""}" onclick="openTab('conflicts')">Suštinski (${doc.conflicts.length})</button>
      <button class="tab ${state.tab === "formal" ? "active" : ""}" onclick="openTab('formal')">Formalni (${doc.formal.length})</button>
    </div>`;
}
function renderItem(item, index) {
  const doc = currentDoc();
  const verdict = item.manual ? "confirmed" : state.verdicts[doc.doc_id][state.tab][index] || "";
  const comment = item.manual ? item.reviewer_note || "" : state.comments[doc.doc_id][state.tab][index] || "";
  const label = state.tab === "conflicts" ? item.conflict_type : item.type;
  const article = item.proposal_article || "-";
  const statusText = verdict === "confirmed" ? "Potvrđeno" : verdict === "false_positive" ? "False positive" : verdict === "uncertain" ? "Nesigurno" : "Pending";
  const diffs = (item.slot_diffs || []).map((diff) => `
    <div class="diff"><div><b>${esc(diff.slot)}</b></div><div class="p">${esc(diff.proposal)}</div><div class="e">${esc(diff.existing)}</div></div>`).join("");
  const formalReason = state.tab === "formal" ? `<div class="reason">${esc(item.reason || "")}</div>` : "";
  const existingHeader = state.tab === "formal" ? "Referenca" : `Važeći ${esc(item.existing_doc_id || "")} čl. ${esc(item.existing_article || "-")}`;
  return `<section class="item ${esc(verdict)}">
    <div class="head">
      <span class="num">${esc(item.id || index + 1)}</span>
      <span class="tag">Predlog čl. ${esc(article)}</span>
      <span class="tag">${esc(label || "-")}</span>
      ${item.rule_id ? `<span class="tag">${esc(item.rule_id)}</span>` : ""}
      ${item.severity ? `<span class="tag">${esc(item.severity)}</span>` : ""}
      ${item.methodology_article ? `<span class="tag">${esc(item.methodology_article)}</span>` : ""}
      <span class="status ${esc(verdict)}">${statusText}</span>
    </div>
    <div class="body">
      ${formalReason}
      <div class="quotes">
        <div class="box"><div class="label">Predlog</div><div class="text">${esc(item.proposal_quote || "")}</div></div>
        <div class="box"><div class="label">${existingHeader}</div><div class="text">${esc(item.existing_quote || item.date_iso || "")}</div></div>
      </div>
      ${diffs}
      ${item.source_path ? `<div class="path">${esc(item.source_path)}</div>` : ""}
      <div class="actions">
        <button class="btn ok ${verdict === "confirmed" ? "active" : ""}" onclick="setVerdict(${index}, 'confirmed')">Potvrdi</button>
        <button class="btn fp ${verdict === "false_positive" ? "active" : ""}" onclick="setVerdict(${index}, 'false_positive')">False positive</button>
        <button class="btn un ${verdict === "uncertain" ? "active" : ""}" onclick="setVerdict(${index}, 'uncertain')">Nesigurno</button>
        ${item.manual ? "" : `<button class="btn rs" onclick="setVerdict(${index}, '')">Poništi</button>`}
      </div>
      <textarea placeholder="Komentar..." onchange="setComment(${index}, this.value)" ${item.manual ? "readonly" : ""}>${esc(comment)}</textarea>
    </div>
  </section>`;
}
function renderAddBox() {
  const typeField = state.tab === "conflicts"
    ? `<input id="newType" placeholder="Tip konflikta">`
    : `<input id="newType" placeholder="Tip formalnog nalaza">`;
  return `<div class="add">
    <b>Dodaj propušteni ${state.tab === "conflicts" ? "konflikt" : "formalni nalaz"}</b>
    <div class="grid">
      <input id="newProposalArticle" placeholder="Član predloga">
      <input id="newExistingDoc" placeholder="Postojeći doc ID">
      <input id="newExistingArticle" placeholder="Postojeći član">
      ${typeField}
    </div>
    <textarea id="newReason" placeholder="Opis / obrazloženje"></textarea>
    <p><button class="btn ok" onclick="addMissing()">Dodaj kao potvrđeno</button></p>
  </div>`;
}
function renderMain() {
  const doc = currentDoc();
  const c = counts(doc, state.tab);
  const width = c.total ? Math.round((100 * c.reviewed) / c.total) : 0;
  document.getElementById("content").innerHTML = `
    <div class="progress"><div class="bar" style="width:${width}%"></div></div>
    ${itemsFor(doc, state.tab).map(renderItem).join("")}
    ${renderAddBox()}`;
}
function render() { renderSidebar(); renderTop(); renderMain(); }
function openDoc(index) { state.doc = index; render(); }
function openTab(tab) { state.tab = tab; render(); }
function setVerdict(index, value) { state.verdicts[currentDoc().doc_id][state.tab][index] = value; render(); }
function setComment(index, value) { state.comments[currentDoc().doc_id][state.tab][index] = value; }
function addMissing() {
  const doc = currentDoc();
  const item = {
    id: `MANUAL_${state.tab.toUpperCase()}_${state.additions[doc.doc_id][state.tab].length + 1}`,
    kind: state.tab === "conflicts" ? "conflict" : "formal",
    manual: true,
    proposal_article: document.getElementById("newProposalArticle").value.trim(),
    existing_doc_id: document.getElementById("newExistingDoc").value.trim(),
    existing_article: document.getElementById("newExistingArticle").value.trim(),
    conflict_type: state.tab === "conflicts" ? document.getElementById("newType").value.trim() : "",
    type: state.tab === "formal" ? document.getElementById("newType").value.trim() : "",
    rule_id: "MANUAL_ADD",
    reason: document.getElementById("newReason").value.trim(),
    proposal_quote: document.getElementById("newReason").value.trim(),
    reviewer_note: document.getElementById("newReason").value.trim()
  };
  if (!item.proposal_article || !(item.conflict_type || item.type) || !item.reason) {
    alert("Popuni bar član predloga, tip i opis.");
    return;
  }
  state.additions[doc.doc_id][state.tab].push(item);
  render();
}
function exportJson() {
  const out = {schema_version: 1, exported_at: new Date().toISOString(), documents: []};
  payload.documents.forEach((doc) => {
    const conflictConfirmed = [];
    const formalConfirmed = [];
    const conflictRejected = [];
    const formalRejected = [];
    const conflictUncertain = [];
    const formalUncertain = [];
    doc.conflicts.forEach((item, index) => {
      const row = {
        proposal_article: item.proposal_article,
        existing_doc_id: item.existing_doc_id,
        existing_article: item.existing_article,
        conflict_type: item.conflict_type,
        rule_id: item.rule_id,
        review_status: state.verdicts[doc.doc_id].conflicts[index] || "pending"
      };
      const note = state.comments[doc.doc_id].conflicts[index];
      if (note) row.reviewer_note = note;
      if (row.review_status === "confirmed") conflictConfirmed.push(row);
      else if (row.review_status === "false_positive") conflictRejected.push(row);
      else if (row.review_status === "uncertain") conflictUncertain.push(row);
    });
    doc.formal.forEach((item, index) => {
      const row = {
        proposal_article: item.proposal_article,
        existing_doc_id: item.existing_doc_id,
        existing_article: item.existing_article,
        type: item.type,
        category: item.category,
        severity: item.severity,
        methodology_article: item.methodology_article,
        date_iso: item.date_iso,
        review_status: state.verdicts[doc.doc_id].formal[index] || "pending"
      };
      const note = state.comments[doc.doc_id].formal[index];
      if (note) row.reviewer_note = note;
      if (row.review_status === "confirmed") formalConfirmed.push(row);
      else if (row.review_status === "false_positive") formalRejected.push(row);
      else if (row.review_status === "uncertain") formalUncertain.push(row);
    });
    state.additions[doc.doc_id].conflicts.forEach((item) => conflictConfirmed.push({
      proposal_article: item.proposal_article, existing_doc_id: item.existing_doc_id,
      existing_article: item.existing_article, conflict_type: item.conflict_type,
      rule_id: "MANUAL_ADD", review_status: "confirmed", reviewer_note: item.reviewer_note
    }));
    state.additions[doc.doc_id].formal.forEach((item) => formalConfirmed.push({
      proposal_article: item.proposal_article, existing_doc_id: item.existing_doc_id,
      existing_article: item.existing_article, type: item.type,
      review_status: "confirmed", reviewer_note: item.reviewer_note
    }));
    out.documents.push({
      doc_id: doc.doc_id,
      expected_conflicts: conflictConfirmed,
      rejected_conflicts: conflictRejected,
      uncertain_conflicts: conflictUncertain,
      expected_formal_findings: formalConfirmed,
      rejected_formal_findings: formalRejected,
      uncertain_formal_findings: formalUncertain
    });
  });
  const blob = new Blob([JSON.stringify(out, null, 2)], {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "manual_gold_reviewed.json";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
document.getElementById("exportBtn").addEventListener("click", exportJson);
render();
"""


def write_html(path: Path, payload: dict[str, Any]) -> None:
    payload_text = html.escape(json.dumps(payload, ensure_ascii=False), quote=False)
    document = f"""<!doctype html>
<html lang="sr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Gold Review</title>
  <style>{CSS}</style>
</head>
<body>
  <div class="layout">
    <aside class="side">
      <div class="brand">
        <h1>Gold Review</h1>
        <p>suštinski i formalni nalazi</p>
      </div>
      <div id="docs"></div>
    </aside>
    <main class="main">
      <div class="top" id="top"></div>
      <div class="content" id="content"></div>
    </main>
  </div>
  <div class="footer">
    <button class="export" id="exportBtn">Preuzmi review JSON</button>
    <span class="muted">Potvrđene stavke iz exporta se mogu ručno preneti u gold fajlove.</span>
  </div>
  <script type="application/json" id="payload">{payload_text}</script>
  <script>{JS}</script>
</body>
</html>
"""
    path.write_text(document, encoding="utf-8")


def main() -> int:
    args = parse_args()
    payload = build_payload(args)
    args.out_data.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_html(args.out_html, payload)
    for doc in payload["documents"]:
        print(f"{doc['doc_id']}: conflicts={doc['counts']['conflicts']} formal={doc['counts']['formal']}")
    print(f"Wrote {args.out_html}")
    print(f"Wrote {args.out_data}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
