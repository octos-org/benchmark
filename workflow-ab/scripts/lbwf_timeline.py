"""Timeline of a trial's tool calls and results with offsets from the start. usage: lbwf_timeline.py <trial dir> [result chars] [cmd chars]"""
import json, sys, glob
from datetime import datetime
T = sys.argv[1]; rc = int(sys.argv[2]) if len(sys.argv) > 2 else 300; cc = int(sys.argv[3]) if len(sys.argv) > 3 else 230
f = glob.glob(T + "/agent/octos-home/users/*/sessions/default.jsonl")[0]
def ts(s): return datetime.fromisoformat(s[:26] + "+00:00")
t0 = None; n = 0
for line in open(f, errors="replace"):
    try: d = json.loads(line)
    except Exception: continue
    if "role" not in d: continue
    t = ts(d["timestamp"]); t0 = t0 or t
    off = (t - t0).total_seconds()
    if d["role"] == "assistant":
        for tc in d.get("tool_calls") or []:
            n += 1
            a = tc.get("arguments") or {}
            if isinstance(a, str):
                try: a = json.loads(a)
                except Exception: a = {"raw": a}
            name = tc.get("name")
            if name == "exec_command": s = a.get("cmd")
            elif name == "workflow_script": s = {k: v for k, v in a.items() if k != "script"}; s["script_lines"] = (a.get("script") or "").count("\n") + 1 if a.get("script") else 0
            else: s = a.get("path") or ""
            extra = {k: v for k, v in a.items() if k in ("yield_time_ms", "timeout_secs")} if name == "exec_command" else ""
            print("[%2d] +%5.0fs %-12s %s %r" % (n, off, name, extra or "", str(s)[:cc]))
        if not d.get("tool_calls"): print("SAY:", str(d.get("content"))[:400].replace("\n", " "))
    elif d["role"] == "tool":
        print("      +%5.0fs -> %r" % (off, str(d.get("content"))[:rc]))
