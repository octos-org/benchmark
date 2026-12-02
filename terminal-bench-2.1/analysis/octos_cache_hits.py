"""Octos TB2.1 (build C) per-trial prompt-cache hit rates, from /tmp/octos_c.json on the EC2 host.
Shows the hit-rate spread, the trials with the lowest hit rate (where the prefix cache broke), and the
per-trial cost split at the Harness Leaderboard's prices ($0.20 fresh, $0.006 cached, $0.60 output per M)."""
import collections
import json

d = json.load(open("/tmp/octos_c.json"))
v = [t for t in d["trials"] if t.get("verdict") in ("pass", "fail") and t.get("in_tok")]
rows = []
for t in v:
    inp = t["in_tok"]; cac = t["cache_tok"] or 0; calls = t["llm_calls"] or 0
    rows.append((cac / inp, inp - cac, inp, calls, t["task"], t["verdict"], t["out_tok"]))
rows.sort()
n = len(rows)
hits = [r[0] for r in rows]
print("hit-rate quantiles min/5/10/25/50%:",
      " ".join(f"{100 * hits[int(q * (n - 1))]:.1f}" for q in (0, .05, .1, .25, .5)))
low = [r for r in rows if r[0] < 0.95]
fresh = sum(r[1] for r in rows)
print(f"trials under 95% hit: {len(low)} of {n}; their fresh input {sum(r[1] for r in low) / 1e3:.0f}k "
      f"of {fresh / 1e3:.0f}k")
for r in rows[:12]:
    print(f"  {100 * r[0]:5.1f}%  fresh {r[1] / 1e3:6.1f}k  input {r[2] / 1e6:5.2f}M  calls {r[3]:4}  {r[5]:4}  {r[4]}")
by_task = collections.defaultdict(lambda: [0, 0])
for r in rows:
    by_task[r[4]][0] += r[1]; by_task[r[4]][1] += r[2]
top = sorted(by_task.items(), key=lambda kv: -kv[1][0])[:6]
print("tasks with the most fresh input:", ", ".join(f"{k} {a / 1e3:.0f}k ({100 * (1 - a / b):.0f}% hit)" for k, (a, b) in top))
inp = sum(r[2] for r in rows); calls = sum(r[3] for r in rows); out = sum(r[6] for r in rows)
print(f"context per call {inp / calls / 1e3:.1f}k; per trial $: fresh {fresh * 0.2 / 1e6 / n:.4f} "
      f"cached {(inp - fresh) * 0.006 / 1e6 / n:.4f} output {out * 0.6 / 1e6 / n:.4f}")
