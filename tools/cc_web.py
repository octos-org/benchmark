"""Every WebSearch / WebFetch call in Claude Code trials: what it asked for and
what came back. Reads <trial>/agent/claude-code.txt (stream-json)."""
import glob
import json
import os
import sys


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(c.get("text") if isinstance(c, dict) else c) for c in content)
    return str(content or "")


for job in sys.argv[1:]:
    print(f"#### {job}")
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        f = os.path.join(t, "agent", "claude-code.txt")
        if not os.path.exists(f):
            continue
        calls = {}
        order = []
        for line in open(f, encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            msg = o.get("message") or {}
            for c in msg.get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name") in ("WebSearch", "WebFetch"):
                    if c.get("id") not in calls:
                        calls[c["id"]] = {"tool": c["name"], "input": c.get("input") or {}, "out": None, "meta": None}
                        order.append(c["id"])
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    calls[c["tool_use_id"]]["out"] = text_of(c.get("content"))
                    calls[c["tool_use_id"]]["err"] = c.get("is_error")
                    tur = o.get("tool_use_result")
                    if isinstance(tur, dict):
                        calls[c["tool_use_id"]]["meta"] = {k: tur.get(k) for k in ("code", "bytes", "url", "durationMs", "durationSeconds") if k in tur}
                        if "results" in tur:
                            n = 0
                            for r in tur.get("results") or []:
                                if isinstance(r, dict):
                                    n += len(r.get("content") or [])
                            calls[c["tool_use_id"]]["meta"]["hits"] = n
        if not order:
            continue
        print(f"== {os.path.basename(t)}: {len(order)} web calls")
        for i in order:
            c = calls[i]
            inp = c["input"]
            ask = inp.get("query") if c["tool"] == "WebSearch" else inp.get("url")
            out = " ".join((c["out"] or "").split())
            print(f"  {c['tool']:<9} {str(ask)[:150]}")
            print(f"            err={c.get('err')} meta={c['meta']} out={out[:260]}")
