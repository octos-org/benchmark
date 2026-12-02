"""Per arm: trials that went online (web tool call or a shell fetch of an external URL),
and mean score of online vs offline trials. Frontier-CS: score = 100 x reward."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
NET = re.compile(r"\b(curl|wget|git\s+clone|pip3?\s+download|requests\.get|urllib\.request|urlopen)\b")
URL = re.compile(r"https?://[^\s'\"\\)]+")
LOCAL = re.compile(r"https?://(localhost|127\.|0\.0\.0\.0|judge|\[::1\])")
WEB_CC = ("WebSearch", "WebFetch")
WEB_OC = ("web_search", "web_fetch", "browser", "search")

def online_cc(t):
    for line in open(os.path.join(t, "agent", "claude-code.txt"), encoding="utf-8", errors="replace"):
        if '"tool_use"' not in line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        for c in (o.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                if c.get("name") in WEB_CC:
                    return True
                cmd = (c.get("input") or {}).get("command") or ""
                if c.get("name") == "Bash" and NET.search(cmd) and any(not LOCAL.match(u) for u in URL.findall(cmd)):
                    return True
    return False

def online_oc(t):
    for f in glob.glob(os.path.join(t, "agent", "octos-home", "context_ledgers", "*.transitions.jsonl")):
        for line in open(f, encoding="utf-8", errors="replace"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for it in (rec.get("transition") or {}).get("items") or []:
                k = it.get("kind")
                if not (isinstance(k, dict) and k.get("type") == "assistant_tool_call"):
                    continue
                name, a = k.get("name"), k.get("arguments") or {}
                if name == "run_tool":
                    name, a = a.get("name"), a.get("arguments") or {}
                if name in WEB_OC:
                    return True
                for key in ("cmd", "command", "script"):
                    v = a.get(key)
                    if isinstance(v, str) and NET.search(v) and any(not LOCAL.match(u) for u in URL.findall(v)):
                        return True
    return False

def score(t):
    p = os.path.join(t, "verifier", "reward.txt")
    try:
        return 100 * float(open(p).read().strip())
    except (OSError, ValueError):
        return None

for spec in sys.argv[1:]:
    name, job = spec.split("=", 1)
    on, off = [], []
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        if not os.path.exists(os.path.join(t, "result.json")):
            continue
        s = score(t)
        if s is None:
            s = 0.0
        cc = os.path.exists(os.path.join(t, "agent", "claude-code.txt"))
        (on if (online_cc(t) if cc else online_oc(t)) else off).append(s)
    n = len(on) + len(off)
    m = lambda xs: f"{sum(xs)/len(xs):.1f}" if xs else "-"
    print(f"{name:<8} trials {n:>2}  online {len(on):>2} ({100*len(on)/max(n,1):.0f}%) mean {m(on):>5}   offline {len(off):>2} mean {m(off):>5}   all {m(on+off)}")
