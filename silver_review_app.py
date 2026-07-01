#!/usr/bin/env python3
"""Review UI for LLM-generated silver positive conflict pairs."""

from __future__ import annotations

import argparse
import html
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse


DEFAULT_DATASET = Path("llm_positive_conflicts_v2_batch25") / "positive_conflict_pairs.jsonl"
DEFAULT_DB = Path("llm_positive_conflicts_v2_batch25") / "silver_review.db"
HOST = "127.0.0.1"
PORT = 8791


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local review UI for silver conflict pairs.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    return parser.parse_args()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as src:
        for line in src:
            if line.strip():
                item = json.loads(line)
                if isinstance(item, dict):
                    rows.append(item)
    return rows


def compact(value: Any, limit: int = 240) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def init_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
              case_id TEXT PRIMARY KEY,
              verdict TEXT NOT NULL,
              note TEXT NOT NULL DEFAULT '',
              updated_at TEXT NOT NULL
            )
            """
        )


def load_reviews(path: Path) -> dict[str, dict[str, str]]:
    with sqlite3.connect(path) as con:
        con.row_factory = sqlite3.Row
        return {
            row["case_id"]: {"verdict": row["verdict"], "note": row["note"], "updated_at": row["updated_at"]}
            for row in con.execute("SELECT * FROM reviews")
        }


def save_review(path: Path, case_id: str, verdict: str, note: str) -> None:
    if verdict not in {"confirmed", "false_positive", "uncertain", "skip"}:
        raise ValueError("Bad verdict.")
    with sqlite3.connect(path) as con:
        con.execute(
            """
            INSERT INTO reviews (case_id, verdict, note, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(case_id) DO UPDATE SET
              verdict = excluded.verdict,
              note = excluded.note,
              updated_at = excluded.updated_at
            """,
            (case_id, verdict, note, utc_now()),
        )


def summary(rows: list[dict[str, Any]], reviews: dict[str, dict[str, str]]) -> dict[str, Any]:
    by_verdict: dict[str, int] = {}
    by_category: dict[str, dict[str, int]] = {}
    by_type: dict[str, dict[str, int]] = {}
    for row in rows:
        case_id = str(row.get("case_id") or "")
        verdict = reviews.get(case_id, {}).get("verdict") or "unreviewed"
        by_verdict[verdict] = by_verdict.get(verdict, 0) + 1
        category = str(row.get("expected_category") or row.get("near_miss_category") or "")
        cstats = by_category.setdefault(category, {})
        cstats[verdict] = cstats.get(verdict, 0) + 1
        type_id = str(row.get("near_miss_conflict_type") or row.get("expected_conflict_type") or "")
        tstats = by_type.setdefault(type_id, {})
        tstats[verdict] = tstats.get(verdict, 0) + 1
    reviewed = len(rows) - by_verdict.get("unreviewed", 0)
    return {
        "total": len(rows),
        "reviewed": reviewed,
        "remaining": by_verdict.get("unreviewed", 0),
        "by_verdict": by_verdict,
        "by_category": by_category,
        "by_type": by_type,
    }


def row_view(row: dict[str, Any], review: dict[str, str] | None) -> dict[str, Any]:
    anchor = row.get("existing_anchor") if isinstance(row.get("existing_anchor"), dict) else {}
    label = str(row.get("label") or "conflict")
    slot_diffs = row.get("slot_diffs") if isinstance(row.get("slot_diffs"), list) else row.get("similar_slots")
    return {
        "id": row.get("id") or "",
        "case_id": row.get("case_id") or "",
        "label": label,
        "category": row.get("expected_category") or row.get("near_miss_category") or "",
        "type": row.get("near_miss_conflict_type") or row.get("expected_conflict_type") or "",
        "negative_strategy": row.get("negative_strategy") or "",
        "legal_area": row.get("legal_area") or "",
        "proposal_text": row.get("proposal_text") or "",
        "existing_text": row.get("existing_text") or "",
        "explanation": row.get("conflict_explanation") or row.get("negative_reason") or "",
        "why_it_is_hard": row.get("why_it_is_hard") or "",
        "slot_diffs": slot_diffs if isinstance(slot_diffs, list) else [],
        "anchor": {
            "assertion_uid": anchor.get("assertion_uid") or "",
            "doc_id": anchor.get("doc_id") or "",
            "article_num": anchor.get("article_num") or "",
            "hierarchy_level": anchor.get("hierarchy_level") or "",
            "source_path": anchor.get("source_path") or "",
        },
        "review": review or {"verdict": "unreviewed", "note": "", "updated_at": ""},
    }


def html_page() -> str:
    return """<!doctype html>
<html lang="sr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Silver Conflict Review</title>
  <style>
*,*::before,*::after{box-sizing:border-box}
body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#f6f7f9;color:#1f2328;font-size:14px;line-height:1.42}
.shell{display:grid;grid-template-columns:280px 1fr;min-height:100vh}
.side{background:#fff;border-right:1px solid #d8dee4;position:sticky;top:0;height:100vh;overflow:auto}
.brand{padding:14px 16px;border-bottom:1px solid #d8dee4}.brand h1{font-size:16px;margin:0 0 4px}.muted{color:#57606a;font-size:12px}
.stats{padding:12px 16px;border-bottom:1px solid #d8dee4}.statline{display:flex;justify-content:space-between;margin:4px 0}
.filters{padding:12px 16px;border-bottom:1px solid #d8dee4;display:grid;gap:8px}
select,input,textarea{border:1px solid #d8dee4;border-radius:5px;padding:7px;font:inherit;width:100%;background:#fff}
.list{padding:8px}.rowbtn{width:100%;border:1px solid transparent;background:#fff;border-radius:5px;text-align:left;padding:8px;margin-bottom:6px;cursor:pointer}
.rowbtn:hover,.rowbtn.active{border-color:#0969da;background:#eef6ff}.rowbtn .id{font-weight:800}.rowbtn .meta{font-size:12px;color:#57606a;margin-top:3px}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#8c959f;margin-right:5px}.dot.confirmed{background:#1a7f37}.dot.false_positive{background:#cf222e}.dot.uncertain{background:#bf8700}.dot.skip{background:#57606a}
.main{min-width:0}.top{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #d8dee4;padding:12px 18px;display:flex;justify-content:space-between;gap:12px;align-items:center}
.title{font-weight:800}.content{padding:16px 18px 80px;max-width:1260px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.chip{background:#eaeef2;border-radius:4px;padding:3px 7px;font-size:12px;color:#3b434b}
.quotes{display:grid;grid-template-columns:1fr 1fr;gap:12px}.box{background:#fff;border:1px solid #d8dee4;border-radius:6px;overflow:hidden;min-width:0}.box h3{font-size:12px;margin:0;padding:7px 9px;background:#f6f8fa;border-bottom:1px solid #d8dee4;text-transform:uppercase}.text{padding:10px;white-space:pre-wrap;word-break:break-word;max-height:310px;overflow:auto}
.diffs{margin-top:12px}.diff{display:grid;grid-template-columns:150px 1fr 1fr;gap:7px;margin-bottom:7px;font-size:12px}.diff div{background:#fff;border:1px solid #d8dee4;border-radius:5px;padding:7px;word-break:break-word}.diff .p{background:#fff1f1}.diff .e{background:#effaf1}
.reason{margin:12px 0;background:#fff8c5;border:1px solid #eac54f;border-radius:6px;padding:9px}
.actions{position:fixed;right:0;bottom:0;left:280px;background:#fff;border-top:1px solid #d8dee4;padding:10px 18px;display:flex;gap:8px;align-items:center}
button{border:0;border-radius:5px;padding:8px 12px;font-weight:800;cursor:pointer}.ok{background:#dafbe1;color:#116329}.ok.active{background:#1a7f37;color:#fff}.bad{background:#ffebe9;color:#82071e}.bad.active{background:#cf222e;color:#fff}.warn{background:#fff8c5;color:#7d4e00}.warn.active{background:#bf8700;color:#fff}.skip{background:#eaeef2;color:#3b434b}.skip.active{background:#57606a;color:#fff}.dark{background:#24292f;color:#fff}
.note{flex:1;min-width:260px}.empty{background:#fff;border:1px solid #d8dee4;border-radius:6px;padding:20px;color:#57606a}
mark{background:#fff176;padding:0 2px;border-radius:2px}
@media(max-width:900px){.shell{grid-template-columns:1fr}.side{position:static;height:auto}.quotes,.diff{grid-template-columns:1fr}.actions{left:0;flex-wrap:wrap}.note{min-width:100%}}
  </style>
</head>
<body>
  <div class="shell">
    <aside class="side">
      <div class="brand"><h1>Silver Conflict Review</h1><div class="muted" id="source"></div></div>
      <div class="stats" id="stats"></div>
      <div class="filters">
        <select id="verdictFilter"><option value="">Sve ocene</option><option value="unreviewed">Neocenjeno</option><option value="confirmed">Jeste konflikt</option><option value="false_positive">Nije konflikt</option><option value="uncertain">Nesigurno</option><option value="skip">Preskočeno</option></select>
        <select id="categoryFilter"><option value="">Sve kategorije</option></select>
        <input id="search" placeholder="Pretraga">
      </div>
      <div class="list" id="list"></div>
    </aside>
    <main class="main">
      <div class="top"><div><div class="title" id="title"></div><div class="muted" id="subtitle"></div></div><button class="dark" onclick="downloadReviewed()">Preuzmi review JSON</button></div>
      <div class="content" id="content"></div>
    </main>
  </div>
  <div class="actions" id="actions"></div>
<script>
var rows=[], filtered=[], active=0, summary=null;
const $=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}[c]));
const regexSpecials = new Set([".","*","+","?","^","$","{","}","(",")","|","[","]",String.fromCharCode(92)]);
function regexEsc(value){
  return [...String(value)].map(ch=>regexSpecials.has(ch) ? "\\\\" + ch : ch).join("");
}
function termsFromDiffs(diffs, side){
  const terms=[];
  for(const d of diffs||[]){
    const raw=String(d?.[side]??"").trim();
    if(!raw) continue;
    if(raw.length>=2 && raw.length<=140) terms.push(raw);
    for(const m of raw.matchAll(/\\b\\d+[\\d\\.\\-]*(?:\\s*(?:dinara|dana|meseci|meseca|godina|godine|casova|sati))?\\b/gi)) terms.push(m[0]);
    for(const m of raw.matchAll(/\\b(?:Ministarstvo|Agencija|Vlada|Komisija|Inspektorat|Republicka komisija|nadlezni organ)[^,.;)]{0,80}/gi)) terms.push(m[0].trim());
  }
  return [...new Set(terms.map(t=>t.replace(/\\s+/g," ").trim()).filter(t=>t.length>=2))].sort((a,b)=>b.length-a.length).slice(0,40);
}
function highlightText(text, side, diffs){
  let out=esc(text);
  const placeholders=[];
  for(const term of termsFromDiffs(diffs,side)){
    const escaped=esc(term);
    if(!escaped) continue;
    const pattern=new RegExp(regexEsc(escaped).replace(/\\s+/g,"\\\\s+"),"gi");
    out=out.replace(pattern,(m)=>{
      const key=`@@HL${placeholders.length}@@`;
      placeholders.push(`<mark>${m}</mark>`);
      return key;
    });
  }
  if(!placeholders.length){
    out=out.replace(/(\\b\\d+[\\d\\.]*\\s*(?:dinara|dana|meseci|godina|godine)?\\b)/gi,"<mark>$1</mark>");
  }
  placeholders.forEach((value,index)=>{out=out.replaceAll(`@@HL${index}@@`,value);});
  return out;
}
async function api(path, opts){const r=await fetch(path,opts); if(!r.ok) throw new Error(await r.text()); return r.json();}
async function load(){const data=await api('/api/state'); rows=data.rows; summary=data.summary; $('source').textContent=data.dataset; fillCategories(); applyFilters(); renderStats();}
function fillCategories(){const cats=[...new Set(rows.map(r=>r.category).filter(Boolean))].sort(); $('categoryFilter').innerHTML='<option value="">Sve kategorije</option>'+cats.map(c=>`<option>${esc(c)}</option>`).join('');}
function verdictText(row){
  if(row?.label==='no_conflict'){
    return {confirmed:'Ispravno nije konflikt', false_positive:'Ipak je konflikt'};
  }
  return {confirmed:'Jeste konflikt', false_positive:'Nije konflikt'};
}
function renderStats(){const v=summary.by_verdict||{}; $('stats').innerHTML=`<div class="statline"><b>Pregledano</b><span>${summary.reviewed}/${summary.total}</span></div><div class="statline"><span>Potvrđeno</span><span>${v.confirmed||0}</span></div><div class="statline"><span>Pogrešno</span><span>${v.false_positive||0}</span></div><div class="statline"><span>Nesigurno</span><span>${v.uncertain||0}</span></div><div class="statline"><span>Ostalo</span><span>${summary.remaining}</span></div>`;}
function applyFilters(){const vf=$('verdictFilter').value, cf=$('categoryFilter').value, q=$('search').value.trim().toLowerCase(); filtered=rows.filter(r=>{const verdict=r.review?.verdict||'unreviewed'; if(vf&&verdict!==vf)return false; if(cf&&r.category!==cf)return false; if(q&&!`${r.case_id} ${r.type} ${r.legal_area} ${r.proposal_text} ${r.existing_text}`.toLowerCase().includes(q))return false; return true;}); if(active>=filtered.length)active=0; renderList(); renderActive();}
function renderList(){const html=filtered.map((r,i)=>{const v=r.review?.verdict||'unreviewed'; return `<button class="rowbtn ${i===active?'active':''}" onclick="active=${i};renderList();renderActive()"><div><span class="dot ${esc(v)}"></span><span class="id">${esc(r.case_id)}</span></div><div class="meta">${esc(r.label)} · ${esc(r.category)} · ${esc(r.type)} · ${esc(r.legal_area)}</div></button>`}).join(''); $('list').innerHTML=html||'<div class="empty">Nema stavki.</div>';}
function renderActive(){
  const r=filtered[active];
  if(!r){$('title').textContent='';$('subtitle').textContent='';$('content').innerHTML='<div class="empty">Nema stavki za izabrane filtere.</div>';$('actions').innerHTML='';return;}
  const v=r.review?.verdict||'unreviewed';
  const labels=verdictText(r);
  $('title').textContent=r.case_id;
  $('subtitle').textContent=`${r.label} · ${r.category} · ${r.type} · ${r.legal_area}`;
  const diffs=(r.slot_diffs||[]).map(d=>`<div class="diff"><div><b>${esc(d.slot)}</b><br><span class="muted">${esc(d.reason||'')}</span></div><div class="p">${esc(d.proposal)}</div><div class="e">${esc(d.existing)}</div></div>`).join('');
  const strategy=r.negative_strategy?`<span class="chip">${esc(r.negative_strategy)}</span>`:'';
  const hard=r.why_it_is_hard?`<div class="reason"><b>Zašto je teško:</b> ${esc(r.why_it_is_hard)}</div>`:'';
  $('content').innerHTML=`<div class="chips"><span class="chip">${esc(r.label)}</span>${strategy}<span class="chip">${esc(r.anchor.doc_id)} čl. ${esc(r.anchor.article_num||'-')}</span><span class="chip">${esc(r.anchor.hierarchy_level||'-')}</span><span class="chip">${esc(r.anchor.assertion_uid||'-')}</span></div><div class="quotes"><div class="box"><h3>Predlog</h3><div class="text">${highlightText(r.proposal_text,'proposal',r.slot_diffs)}</div></div><div class="box"><h3>Važeći propis</h3><div class="text">${highlightText(r.existing_text,'existing',r.slot_diffs)}</div></div></div>${diffs?`<div class="diffs">${diffs}</div>`:''}<div class="reason">${esc(r.explanation||'')}</div>${hard}<div class="muted">${esc(r.anchor.source_path||'')}</div>`;
  $('actions').innerHTML=`<button class="ok ${v==='confirmed'?'active':''}" onclick="save('confirmed')">${esc(labels.confirmed)}</button><button class="bad ${v==='false_positive'?'active':''}" onclick="save('false_positive')">${esc(labels.false_positive)}</button><button class="warn ${v==='uncertain'?'active':''}" onclick="save('uncertain')">Nesigurno</button><button class="skip ${v==='skip'?'active':''}" onclick="save('skip')">Preskoči</button><textarea class="note" id="note" placeholder="Komentar" onblur="saveNoteDraft()">${esc(r.review?.note||'')}</textarea>`;
}
async function save(verdict){const r=filtered[active]; const note=$('note')?.value||''; const data=await api('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:r.case_id,verdict,note})}); const updated=data.row; const idx=rows.findIndex(x=>x.case_id===updated.case_id); if(idx>=0) rows[idx]=updated; summary=data.summary; renderStats(); applyFilters(); if(filtered.length && active<filtered.length-1){active++; renderList(); renderActive();}}
async function saveNoteDraft(){const r=filtered[active]; const verdict=r?.review?.verdict; if(!r||!verdict||verdict==='unreviewed')return; const note=$('note')?.value||''; const data=await api('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:r.case_id,verdict,note})}); const idx=rows.findIndex(x=>x.case_id===data.row.case_id); if(idx>=0) rows[idx]=data.row; summary=data.summary; renderStats();}
async function downloadReviewed(){window.location='/api/export';}
Object.assign(window,{downloadReviewed,save,saveNoteDraft,applyFilters,renderList,renderActive});
$('verdictFilter').onchange=applyFilters; $('categoryFilter').onchange=applyFilters; $('search').oninput=applyFilters;
document.addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA'||e.target.tagName==='INPUT')return; if(e.key==='j'||e.key==='ArrowDown'){active=Math.min(active+1,filtered.length-1);renderList();renderActive();} if(e.key==='k'||e.key==='ArrowUp'){active=Math.max(active-1,0);renderList();renderActive();} if(e.key==='1')save('confirmed'); if(e.key==='2')save('false_positive'); if(e.key==='3')save('uncertain');});
load().catch(e=>{$('content').innerHTML=`<div class="empty">${esc(e.message)}</div>`});
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    rows: list[dict[str, Any]] = []
    by_case: dict[str, dict[str, Any]] = {}
    db_path: Path
    dataset_path: Path

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_text(self, text: str, content_type: str = "text/html; charset=utf-8") -> None:
        data = text.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def current_rows(self) -> list[dict[str, Any]]:
        reviews = load_reviews(self.db_path)
        return [row_view(row, reviews.get(str(row.get("case_id") or ""))) for row in self.rows]

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_text(html_page())
            return
        if parsed.path == "/api/state":
            rows = self.current_rows()
            self.send_json(
                {
                    "dataset": str(self.dataset_path),
                    "rows": rows,
                    "summary": summary(self.rows, load_reviews(self.db_path)),
                }
            )
            return
        if parsed.path == "/api/export":
            rows = self.current_rows()
            payload = {
                "schema_version": 1,
                "dataset": str(self.dataset_path),
                "exported_at": utc_now(),
                "summary": summary(self.rows, load_reviews(self.db_path)),
                "rows": rows,
            }
            data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="silver_conflict_reviewed.json"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/review":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            payload = self.read_body()
            case_id = str(payload.get("case_id") or "")
            if case_id not in self.by_case:
                raise ValueError("Unknown case_id.")
            verdict = str(payload.get("verdict") or "")
            note = str(payload.get("note") or "")
            save_review(self.db_path, case_id, verdict, note)
            reviews = load_reviews(self.db_path)
            self.send_json(
                {
                    "row": row_view(self.by_case[case_id], reviews.get(case_id)),
                    "summary": summary(self.rows, reviews),
                }
            )
        except Exception as exc:  # noqa: BLE001
            self.send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)


def main() -> int:
    args = parse_args()
    if not args.dataset.exists():
        print(f"Dataset does not exist: {args.dataset}", file=sys.stderr)
        return 2
    init_db(args.db)
    rows = read_jsonl(args.dataset)
    Handler.rows = rows
    Handler.by_case = {str(row.get("case_id") or ""): row for row in rows}
    Handler.db_path = args.db
    Handler.dataset_path = args.dataset
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Review UI: http://{args.host}:{args.port}/")
    print(f"Dataset: {args.dataset}")
    print(f"Review DB: {args.db}")
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
