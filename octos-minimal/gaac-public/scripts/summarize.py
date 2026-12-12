#!/usr/bin/env python3
"""Per-arm totals for the GAAC public debugging set from data/runs.csv.

usage: python3 -I summarize.py [runs.csv]
"""
import csv, os, statistics as st, sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data", "runs.csv")
rows = list(csv.DictReader(open(path)))
arms = list(dict.fromkeys(r["arm"] for r in rows))
def n(x): return float(x) if x not in ("", None) else 0.0

out = defaultdict(list)
for arm in arms:
    rs = [r for r in rows if r["arm"] == arm]
    fin = [r for r in rs if r["track"] == "finance"]; dr = [r for r in rs if r["track"] == "deep-research"]
    full = lambda r: r["deliverables"] == r["deliverables_required"]
    scored = [n(r["grader_score"]) for r in rs if r["grader_score"] != ""]
    out["Runs passing (score ≥ 60)"].append(f"{sum(s >= 60 for s in scored)} / {len(rs)}")
    out["Finance: all 12 files delivered"].append(f"{sum(map(full, fin))} / {len(fin)}")
    out["Deep research: report delivered"].append(f"{sum(map(full, dr))} / {len(dr)}")
    out["Graded runs, nonzero score"].append(f"{len(scored)}, {sum(s > 0 for s in scored)}")
    out["Hit the time limit"].append(str(sum(r["timed_out"] == "True" for r in rs)))
    out["Exited early with code 1"].append(str(sum(r["exit_code"] == "1" for r in rs)))
    fr = [r for r in fin if n(r["model_requests"]) > 1]
    out["Finance, mean requests per run"].append(f"{st.mean(n(r['model_requests']) for r in fr):.0f}")
    out["Finance, mean input tokens per run"].append(f"{st.mean(n(r['input_tokens']) for r in fr) / 1e6:.1f}M")
    out["Finance, mean output tokens per run"].append(f"{st.mean(n(r['output_tokens']) for r in fr) / 1e3:.0f}k")
print("| | " + " | ".join(arms) + " |"); print("|---" * (len(arms) + 1) + "|")
for k, v in out.items(): print(f"| {k} | " + " | ".join(v) + " |")
