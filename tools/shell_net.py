"""Shell commands that reach the internet (curl, wget, git clone, pip download,
python requests/urllib) in Claude Code or Octos trials. Local hosts are ignored."""
import glob
import json
import os
import re
import sys

NET = re.compile(r"\b(curl|wget|git\s+clone|pip3?\s+download|requests\.get|urllib\.request|urlopen)\b")
URL = re.compile(r"https?://[^\s'\"\\)]+")
LOCAL = re.compile(r"https?://(localhost|127\.|0\.0\.0\.0|judge|\[::1\])")


def cc_commands(t):
    f = os.path.join(t, "agent", "claude-code.txt")
    seen = set()
    for line in open(f, encoding="utf-8", errors="replace"):
        if '"tool_use"' not in line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        for c in (o.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Bash" and c.get("id") not in seen:
                seen.add(c.get("id"))
                yield (c.get("input") or {}).get("command") or ""


def octos_commands(t):
    seen = set()
    for f in sorted(glob.glob(os.path.join(t, "agent", "octos-home", "context_ledgers", "*.transitions.jsonl"))):
        for line in open(f, encoding="utf-8", errors="replace"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for it in (rec.get("transition") or {}).get("items") or []:
                k = it.get("kind")
                if isinstance(k, dict) and k.get("type") == "assistant_tool_call" and k.get("call_id") not in seen:
                    seen.add(k.get("call_id"))
                    a = k.get("arguments") or {}
                    if k.get("name") == "run_tool":
                        a = a.get("arguments") or {}
                    for key in ("cmd", "command", "script"):
                        if isinstance(a.get(key), str):
                            yield a[key]


for job in sys.argv[1:]:
    hits = 0
    trials = sorted(glob.glob(os.path.join(job, "*__*")))
    for t in trials:
        cc = os.path.exists(os.path.join(t, "agent", "claude-code.txt"))
        cmds = list(cc_commands(t) if cc else octos_commands(t))
        bad = []
        for c in cmds:
            if NET.search(c):
                urls = [u for u in URL.findall(c) if not LOCAL.match(u)]
                if urls:
                    bad.append(urls[0][:120])
        if bad:
            hits += 1
            print(f"   {os.path.basename(t)}: {len(bad)} shell fetches, e.g. {bad[:3]}")
    print(f"== {job}: {hits} of {len(trials)} trials fetched from the internet in a shell command")
