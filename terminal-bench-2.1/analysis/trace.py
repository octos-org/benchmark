"""Run-length-compressed trace of one Octos trial: tool calls with args and output previews, plus reasoning snippets."""
import json, sys, glob, re
from pathlib import Path
d = Path.home() / "hlb-local/jobs" / sys.argv[1]
start, limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0, int(sys.argv[3]) if len(sys.argv) > 3 else 60
items, seen = [], set()
for f in sorted(glob.glob(str(d / "agent/octos-home/context_ledgers/*.transitions.jsonl"))):
    for line in open(f, errors="replace"):
        try: its = json.loads(line)["transition"].get("items") or []
        except Exception: continue
        for it in its:
            if it.get("id") in seen: continue
            seen.add(it.get("id")); items.append(it.get("kind") or {})
out = {}
for k in items:
    if k.get("type") == "tool_output":
        e = k.get("envelope") or {}; out[e.get("tool_call_id")] = ((e.get("ui_preview") or {}).get("content") or "")
rows = []
for k in items:
    t = k.get("type")
    if t == "assistant_tool_call":
        a = json.dumps(k.get("arguments"), ensure_ascii=False)
        o = re.sub(r"\s+", " ", out.get(k.get("call_id"), ""))
        rows.append(f"CALL {k.get('name')} {a[:150]}  => {o[:110]}")
    elif t in ("assistant_reasoning", "assistant_final") and (k.get("content") or "").strip():
        rows.append(f"  [{t[10:]}] " + re.sub(r"\s+", " ", k["content"])[:160])
comp, prev, n = [], None, 0
for r in rows:
    key = r[:90]
    if key == prev: n += 1; continue
    if prev is not None: comp.append(last + (f"   (x{n})" if n > 1 else ""))
    prev, last, n = key, r, 1
comp.append(last + (f"   (x{n})" if n > 1 else ""))
print(f"{sys.argv[1]}: {sum(1 for r in rows if r.startswith('CALL'))} calls, {len(comp)} compressed rows; showing {start}..{start+limit}")
for i, r in enumerate(comp[start:start + limit], start): print(f"{i:3} {r}")
