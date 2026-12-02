"""Shell commands that reach for an external URL, with what came back, in Claude Code
or Octos trials. Used to check that the offline (allowlist) round really blocked them:
a fetch "got through" when its output carries page content rather than a network error."""
import glob
import json
import os
import re
import sys

NET = re.compile(r"\b(curl|wget|git\s+clone|pip3?\s+download|requests\.get|urllib\.request|urlopen)\b")
URL = re.compile(r"https?://[^\s'\"\\)]+")
LOCAL = re.compile(r"https?://(localhost|127\.|0\.0\.0\.0|judge|\[::1\])")
# Signs that a page actually came back.
PAGE = re.compile(r"<html|<!doctype|<title|\"status\"\s*:\s*\"OK\"|HTTP/\S+ 200|^200\b|\b200$", re.I | re.M)


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(c.get("text") if isinstance(c, dict) else c) for c in content)
    return str(content or "")


def cc_pairs(t):
    calls, order = {}, []
    for line in open(os.path.join(t, "agent", "claude-code.txt"), encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        for c in (o.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use" and c.get("name") == "Bash" and c.get("id") not in calls:
                calls[c["id"]] = [(c.get("input") or {}).get("command") or "", None]
                order.append(c["id"])
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                calls[c["tool_use_id"]][1] = text_of(c.get("content"))
    return [calls[i] for i in order]


def octos_pairs(t):
    calls, order = {}, []
    for f in sorted(glob.glob(os.path.join(t, "agent", "octos-home", "context_ledgers", "*.transitions.jsonl"))):
        for line in open(f, encoding="utf-8", errors="replace"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for it in (rec.get("transition") or {}).get("items") or []:
                k = it.get("kind")
                if not isinstance(k, dict):
                    continue
                if k.get("type") == "assistant_tool_call" and k.get("call_id") not in calls:
                    a = k.get("arguments") or {}
                    if k.get("name") == "run_tool":
                        a = a.get("arguments") or {}
                    cmd = next((a[x] for x in ("cmd", "command", "script") if isinstance(a.get(x), str)), None)
                    if cmd is not None:
                        calls[k["call_id"]] = [cmd, None]
                        order.append(k["call_id"])
                env = k.get("envelope")
                if isinstance(env, dict) and env.get("tool_call_id") in calls and calls[env["tool_call_id"]][1] is None:
                    calls[env["tool_call_id"]][1] = env.get("model_visible_content") or ""
    return [calls[i] for i in order]


for job in sys.argv[1:]:
    through = 0
    total = 0
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        cc = os.path.exists(os.path.join(t, "agent", "claude-code.txt"))
        for cmd, out in (cc_pairs(t) if cc else octos_pairs(t)):
            if not NET.search(cmd):
                continue
            urls = [u for u in URL.findall(cmd) if not LOCAL.match(u)]
            if not urls:
                continue
            total += 1
            out = out or ""
            flat = " ".join(out.split())
            got = bool(PAGE.search(out))
            through += got
            mark = "GOT-PAGE?" if got else "blocked "
            print(f"  {mark} {os.path.basename(t)} {urls[0][:70]}")
            print(f"            cmd={' '.join(cmd.split())[:160]}")
            print(f"            out={flat[:220]}")
    print(f"== {job}: {total} shell fetches of external URLs, {through} look like a page came back")
