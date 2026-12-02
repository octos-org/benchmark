"""Every web call (web_search, web_fetch, browser, search) in Octos trials, direct or
through run_tool, with what came back. Reads the trial's context-ledger transitions.
Output format matches cc_web.py, so the same summary works for both harnesses."""
import glob
import json
import os
import sys

WEB = ("web_search", "web_fetch", "browser", "search")
LABEL = {"web_search": "WebSearch", "search": "WebSearch", "web_fetch": "WebFetch", "browser": "Browser"}

for job in sys.argv[1:]:
    print(f"#### {job}")
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        items = []
        for f in sorted(glob.glob(os.path.join(t, "agent", "octos-home", "context_ledgers", "*.transitions.jsonl"))):
            with open(f, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    for it in (rec.get("transition") or {}).get("items") or []:
                        if isinstance(it.get("kind"), dict):
                            items.append(it["kind"])
        calls = {}
        order = []
        for k in items:
            if k.get("type") == "assistant_tool_call":
                name, args = k.get("name"), k.get("arguments") or {}
                if name == "run_tool":
                    name, args = args.get("name"), args.get("arguments") or {}
                if name in WEB and k.get("call_id") not in calls:
                    calls[k["call_id"]] = {"tool": LABEL[name], "args": args, "out": None}
                    order.append(k["call_id"])
            env = k.get("envelope")
            if isinstance(env, dict) and env.get("tool_call_id") in calls:
                c = calls[env["tool_call_id"]]
                if c["out"] is None:
                    c["out"] = env.get("model_visible_content") or ""
        if not order:
            continue
        print(f"== {os.path.basename(t)}: {len(order)} web calls")
        for i in order:
            c = calls[i]
            a = c["args"]
            ask = a.get("query") or a.get("url") or json.dumps(a, ensure_ascii=False)
            out = " ".join((c["out"] or "").split())
            low = out[:400].lower()
            code = 200 if c["tool"] != "WebSearch" and out and not any(
                s in low for s in ("error", "forbidden", "failed", "403", "404", "timed out", "blocked")) else None
            print(f"  {c['tool']:<9} {str(ask)[:150]}")
            print(f"            err=None meta={{'code': {code}}} out={out[:260]}")
