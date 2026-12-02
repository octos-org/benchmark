"""Per-call prompt sizes from Octos's stderr: how much input sits above a context cap, and the read_file ping-pong count."""
import json, re, glob, collections
from pathlib import Path
ROOT = Path.home() / "hlb-local/jobs"
trials = [t for t in json.load(open(Path.home() / "hlb-local/c-trials.json"))["trials"] if t["verdict"] in ("pass", "fail")]
tot = 0; above = collections.Counter(); calls_over = collections.Counter(); n = 0
for t in trials:
    f = ROOT / t["job"] / t["trial"] / "agent/octos.stderr.log"
    if not f.exists(): continue
    for line in open(f, errors="replace"):
        if "LLM response received" not in line: continue
        g = dict(re.findall(r"(input_tokens|cache_read_tokens)=(\d+)", line)); c = int(g.get("input_tokens", 0)) + int(g.get("cache_read_tokens", 0))
        tot += c; n += 1
        for cap in (64_000, 100_000, 128_000):
            above[cap] += max(0, c - cap); calls_over[cap] += c > cap
print(f"{n} model calls, {tot/1e6:.0f}M prompt tokens")
for cap in (64_000, 100_000, 128_000):
    print(f"  above {cap//1000}k: {calls_over[cap]} calls ({100*calls_over[cap]/n:.1f}%), {above[cap]/1e6:.1f}M tokens ({100*above[cap]/tot:.0f}% of all prompt tokens) ~ ${above[cap]*0.006/1e6/len(trials):.4f}/trial at the cached price")
d = ROOT / "octos-tb21-low-ck3-20261123-0920/financial-document-processor__RgaPRjc"
seq = []
for f in sorted(glob.glob(str(d / "agent/octos-home/context_ledgers/*.transitions.jsonl"))):
    seen = set()
    for line in open(f, errors="replace"):
        try: items = json.loads(line)["transition"].get("items") or []
        except Exception: continue
        for it in items:
            k = it.get("kind") or {}
            if k.get("type") == "assistant_tool_call" and k.get("name") == "read_file" and k.get("call_id") not in seen:
                seen.add(k.get("call_id")); seq.append(tuple(Path(x.get("path", "")).name for x in (k.get("arguments") or {}).get("files") or []))
c = collections.Counter(seq)
print("RgaPRjc read_file calls:", len(seq), "| most common:", c.most_common(3))
first_pp = next(i for i in range(len(seq) - 3) if seq[i] == seq[i+2] and seq[i+1] == seq[i+3] and seq[i] != seq[i+1])
print(f"ping-pong between two images starts at read #{first_pp} and covers {sum(1 for s in seq[first_pp:] if s in (seq[first_pp], seq[first_pp+1]))} of the remaining {len(seq)-first_pp} reads")
