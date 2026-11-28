#!/usr/bin/env python3
"""Render traceability audit logs as a CoreStory-branded audit-trail page.

Usage: python3 build_audit.py [--title "System name"] <audit-UC1.jsonl> [<audit-UC2.jsonl> ...] <out.html>

Each line of an audit log is one CoreStory call:
  {"seq": 1, "ts_utc": "2026-01-01T12:00:00Z", "use_case": "UC1", "tool": "rules_for",
   "purpose": "why you asked", "query": "the arguments, as text", "result_summary": "what came back",
   "fed_rules": ["BR-04"]}
`use_case` falls back to a UC id found in the file name; `query` may also be given as `lookup`.
"""
import html, json, os, re, sys

args = sys.argv[1:]
title = "the ingested system"
if len(args) >= 2 and args[0] == "--title":
    title, args = args[1], args[2:]
if len(args) < 2:
    sys.exit(__doc__)

rows = []
for path in args[:-1]:
    m = re.search(r"(UC[0-9A-Za-z_-]+?)(?:\.jsonl)?$", os.path.basename(path))
    default_uc = m.group(1) if m else ""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            r["uc"] = r.get("use_case") or default_uc
            r["tool"] = r.get("tool") or "unknown"
            q = r.get("query") or r.get("lookup") or ""
            r["query"] = q if isinstance(q, str) else json.dumps(q, ensure_ascii=False)
            r.setdefault("result_summary", "")
            r.setdefault("ts_utc", "")
            rows.append(r)
rows.sort(key=lambda r: (r["uc"], r.get("seq", 0)))
tools = {}
for r in rows:
    t = r["tool"].split("__")[-1]
    tools[t] = tools.get(t, 0) + 1
fed = sorted({x for r in rows for x in r.get("fed_rules") or []})

def esc(s): return html.escape(str(s))

trs = "\n".join(
    f"<tr><td class='mono'>{esc(r['uc'])} #{r.get('seq', '')}</td><td class='mono'>{esc(r['ts_utc'][11:16])} UTC</td>"
    f"<td><span class='chip'>{esc(r['tool'].split('__')[-1])}</span></td>"
    f"<td class='q'>{('<b>'+esc(r['purpose'])+'</b>') if r.get('purpose') else ''}<details><summary>query</summary><code>{esc(r['query'])}</code></details></td><td>{esc(r['result_summary'])}</td>"
    f"<td>{' '.join(f'<span class=rule>{esc(x)}</span>' for x in r.get('fed_rules') or []) or '<span class=muted>—</span>'}</td></tr>"
    for r in rows)
stats = "".join(f"<div class='stat'><b>{n}</b><span>{esc(t)}</span></div>" for t, n in sorted(tools.items(), key=lambda x: -x[1]))

with open(args[-1], "w", encoding="utf-8") as f:
    f.write(f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<title>CoreStory Audit Trail · {esc(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@700&family=Roboto+Mono:wght@400&family=Roboto:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--gold:#FFD83A;--gold-tint:#FFF6CC;--ink:#1A1A1A;--g7:#555;--g3:#D6D6D6;--g1:#F2F2F2;--teal:#378794}}
body{{margin:0;font:14px/1.5 Roboto,Arial,sans-serif;color:var(--ink);background:#F8F8F8}}
header{{background:#000;color:#fff;padding:22px 40px;border-bottom:4px solid var(--gold)}}
header h1{{font:700 26px 'Roboto Condensed',sans-serif;margin:0}} header h1 span{{color:var(--gold)}}
header p{{margin:4px 0 0;color:#ccc}}
main{{padding:28px 40px}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}}
.stat{{background:#fff;border:1px solid var(--g3);border-top:3px solid var(--gold);padding:12px 18px;min-width:120px}}
.stat b{{display:block;font:700 26px 'Roboto Condensed'}} .stat span{{color:var(--g7);font-size:12px}}
.note{{background:var(--gold-tint);border-left:4px solid var(--gold);padding:12px 16px;margin-bottom:20px;max-width:1100px}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--g3)}}
th{{text-align:left;font:700 12px 'Roboto Condensed';text-transform:uppercase;letter-spacing:.05em;background:var(--g1);padding:10px;border-bottom:2px solid var(--gold)}}
td{{padding:10px;border-bottom:1px solid var(--g1);vertical-align:top}}
.mono{{font-family:'Roboto Mono',monospace;white-space:nowrap;color:var(--g7)}}
.chip{{font:12px 'Roboto Mono';background:#E8F3F5;color:var(--teal);padding:2px 6px;border-radius:3px;white-space:nowrap}}
.rule{{font:12px 'Roboto Mono';background:var(--gold-tint);padding:1px 5px;border-radius:3px;margin:0 2px 2px 0;display:inline-block}}
.muted{{color:#aaa}}
table{{table-layout:fixed}} th:nth-child(1){{width:80px}} th:nth-child(2){{width:80px}} th:nth-child(3){{width:110px}} th:nth-child(4){{width:34%}} th:nth-child(6){{width:16%}}
.q code{{display:block;font:11px 'Roboto Mono',monospace;white-space:pre-wrap;word-break:break-all;background:#F2F2F2;padding:6px;margin-top:4px;color:#555}}
td{{overflow-wrap:anywhere}} summary{{cursor:pointer;color:#378794;font-size:12px}}
</style></head><body>
<header><h1>Core<span>Story</span> · Audit Trail</h1>
<p>Every CoreStory call behind the traceability report · {esc(title)} · {len(rows)} calls · {len(fed)} business rules fed</p></header>
<main><div class="stats"><div class="stat"><b>{len(rows)}</b><span>CoreStory lookups</span></div><div class="stat"><b>{len(fed)}</b><span>rules traced to a call</span></div>{stats}</div>
<div class="note">Each row is one call to CoreStory's knowledge graph of {esc(title)}: what was asked, what came back, and which business rules it fed. Every rule was then verified against source with a file:line anchor; where an answer and the source disagreed, the source won and the rule records it.</div>
<table><thead><tr><th>#</th><th>Time</th><th>Tool</th><th>Query</th><th>Result</th><th>Fed rules</th></tr></thead><tbody>
{trs}
</tbody></table></main></body></html>""")
print("wrote", args[-1], len(rows), "rows")
