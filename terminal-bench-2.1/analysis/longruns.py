"""Summarise what Octos did in its long TB2.1 runs (build C): time split, tool mix, repetition."""
import json, re, sys, glob, collections, statistics as st
from datetime import datetime
from pathlib import Path
ROOT = Path.home() / "hlb-local/jobs"
trials = [t for t in json.load(open(Path.home() / "hlb-local/c-trials.json"))["trials"] if t["verdict"] in ("pass", "fail")]
ts_re = re.compile(r"^(\S+Z)\s+\w+\s+[\w:]+:\s+(.*)$")
def when(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
def calls_of(d):
    seen, out = set(), []
    for f in sorted(glob.glob(str(d / "agent/octos-home/context_ledgers/*.transitions.jsonl"))):
        for line in open(f, errors="replace"):
            try: items = json.loads(line)["transition"].get("items") or []
            except Exception: continue
            for it in items:
                k = it.get("kind") or {}
                if k.get("type") == "assistant_tool_call" and k.get("call_id") not in seen:
                    seen.add(k.get("call_id")); out.append((k.get("name"), k.get("arguments") or {}))
    return out
def stderr_profile(d):
    llm = tool = 0.0; open_llm = open_tool = None; ctx = []
    for line in open(d / "agent/octos.stderr.log", errors="replace"):
        m = ts_re.match(line)
        if not m: continue
        t, msg = when(m.group(1)), m.group(2)
        if msg.startswith("calling LLM"): open_llm = t
        elif msg.startswith("LLM response received") and open_llm:
            llm += (t - open_llm).total_seconds(); open_llm = None
            g = dict(re.findall(r"(input_tokens|cache_read_tokens|output_tokens)=(\d+)", msg))
            ctx.append(int(g.get("input_tokens", 0)) + int(g.get("cache_read_tokens", 0)))
        elif msg.startswith("executing tool batch"): open_tool = t
        elif msg.startswith("all tools in batch completed") and open_tool:
            tool += (t - open_tool).total_seconds(); open_tool = None
    return llm, tool, ctx
def norm(name, a):
    if name == "exec_command":
        c = re.sub(r"\s+", " ", str(a.get("cmd") or a.get("command") or "")).strip()
        c = re.sub(r"^cd \S+ && ", "", c)
        return "exec: " + c[:70]
    p = a.get("path") or a.get("file_path") or ",".join(Path(f.get("path", "")).name for f in (a.get("files") or []) if isinstance(f, dict)) or json.dumps(a)[:60]
    return f"{name}: {p}"
def family(name, a):
    if name != "exec_command": return name
    c = re.sub(r"^cd \S+ && ", "", str(a.get("cmd") or a.get("command") or "").strip())
    w = c.split()[0] if c.split() else ""
    return "exec:" + Path(w).name[:18]
rows, agg_long, agg_short = [], collections.Counter(), collections.Counter()
prof = {"long": [0, 0, 0, 0], "short": [0, 0, 0, 0]}  # llm s, tool s, agent s, calls
for t in trials:
    d = ROOT / t["job"] / t["trial"]
    if not (d / "agent/octos.stderr.log").exists(): continue
    long = (t["llm_calls"] or 0) > 60
    llm, tool, ctx = stderr_profile(d)
    p = prof["long" if long else "short"]; p[0] += llm; p[1] += tool; p[2] += t["agent_s"] or 0; p[3] += t["llm_calls"] or 0
    cs = calls_of(d)
    (agg_long if long else agg_short).update(family(n, a) for n, a in cs)
    if not long: continue
    keys = [norm(n, a) for n, a in cs]
    top = collections.Counter(keys).most_common(1)[0] if keys else ("", 0)
    edits = collections.Counter(norm(n, a) for n, a in cs if n in ("edit_file", "write_file"))
    rows.append((t["llm_calls"], t["task"], t["verdict"] + ("/TO" if t["timeout"] else ""), round(t["agent_s"]), llm, tool,
                 len(set(keys)), len(keys), sum(edits.values()), edits.most_common(1)[0] if edits else ("", 0), top, max(ctx) if ctx else 0, ctx))
print("time split            llm s/call  tool s/call  other s/call   (calls)")
for k, (l, tl, a, c) in prof.items(): print(f"  {k:5} trials        {l/c:6.1f}      {tl/c:6.1f}      {(a-l-tl)/c:6.1f}     ({c:.0f})")
for name, agg in (("long", agg_long), ("short", agg_short)):
    tot = sum(agg.values()); print(f"\ntool mix, {name} trials ({tot} calls):", ", ".join(f"{k} {100*v/tot:.0f}%" for k, v in agg.most_common(12)))
print("\ncalls task                         verdict  agent_s  llm%  tool%  distinct/total  edits  most-edited (n)                     max ctx  ctx shrinks")
for r in sorted(rows, key=lambda r: -r[0]):
    calls, task, v, ag, llm, tool, dist, tot, ne, me, top, mx, ctx = r
    shrinks = sum(1 for a, b in zip(ctx, ctx[1:]) if b < a * 0.7)
    print(f"{calls:5} {task:28} {v:8} {ag:6} {100*llm/ag:5.0f} {100*tool/ag:5.0f}   {dist:4}/{tot:<4}      {ne:4}  {me[0][-34:]:34} {me[1]:3}  {mx/1e3:6.0f}k  {shrinks}")
    print(f"      top repeat x{top[1]}: {top[0][:110]}")
