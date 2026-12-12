#!/usr/bin/env python3
"""Recompute the GAAC 5x5 table from data/runs.csv.

usage: python3 -I summarize.py [runs.csv]

Qualified tasks per GPU-hour = qualified runs / (4 GPUs x summed wall time of
counted runs), as the GAAC runner scores it. The 95% interval resamples tasks
(B=2000, percentile), the runner's own method; seeds differ, so the last digit
can differ from the runner's printout.
"""
import csv, os, random, statistics as st, sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data", "runs.csv")
runs = defaultdict(list)
for r in csv.DictReader(open(path)):
    runs[r["arm"]].append(r)

def f(x): return float(x) if x not in ("", None) else 0.0
def qpg(rs): return sum(r["qualified"] == "True" for r in rs) / (4 * sum(f(r["wall_s"]) for r in rs) / 3600)

def ci(rs, b=2000, seed=20261208):
    by = defaultdict(list)
    for r in rs: by[r["task"]].append(r)
    tasks, rnd, vals = list(by), random.Random(seed), []
    for _ in range(b):
        vals.append(qpg([r for t in (rnd.choice(tasks) for _ in tasks) for r in by[t]]))
    vals.sort()
    return vals[int(0.025 * b)], vals[int(0.975 * b) - 1]

print("| | " + " | ".join(runs) + " |")
print("|---" * (len(runs) + 1) + "|")
rows = defaultdict(list)
for arm, all_rs in runs.items():
    rs = [r for r in all_rs if r["counted"] == "True"]
    wall = [f(r["wall_s"]) for r in rs]; inp = [f(r["input_tokens"]) for r in rs]
    lo, hi = ci(rs)
    rows["Counted runs / qualified"].append(f"{len(rs)} / {sum(r['qualified'] == 'True' for r in rs)}")
    rows["Excluded (upstream error)"].append(str(len(all_rs) - len(rs)))
    rows["Qualified tasks per GPU-hour [95%]"].append(f"{qpg(rs):.2f} [{lo:.2f}, {hi:.2f}]")
    rows["Wall time, mean / median"].append(f"{st.mean(wall):.1f} s / {st.median(wall):.1f} s")
    rows["Model requests per run"].append(f"{st.mean(f(r['model_requests']) for r in rs):.2f}")
    rows["Input tokens, mean / median"].append(f"{st.mean(inp):,.0f} / {st.median(inp):,.0f}")
    rows["Output tokens, mean"].append(f"{st.mean(f(r['output_tokens']) for r in rs):,.0f}")
    rows["Cached / input"].append(f"{sum(f(r['cached_tokens']) for r in rs) / sum(inp):.1%}")
    rows["Token cost per run"].append(f"${st.mean(f(r['token_cost_usd']) for r in rs):.5f}")
    rows["Mean score"].append(f"{st.mean(f(r['quality_score']) for r in rs):.1f}")
for k, v in rows.items():
    print(f"| {k} | " + " | ".join(v) + " |")
