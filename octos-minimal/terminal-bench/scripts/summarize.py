#!/usr/bin/env python3
"""Recompute the Terminal-Bench results tables from data/per_task.csv.

A task is dropped for both arms when either arm's agent never started
(zero model requests). Pass rates use a Wilson 95% interval; the paired
comparison is an exact two-sided McNemar test on discordant tasks.

usage: python3 -I summarize.py [per_task.csv]
"""
import csv, math, os, statistics as st, sys
from collections import Counter, defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data", "per_task.csv")
rows = list(csv.DictReader(open(path)))
by_task = defaultdict(dict)
for r in rows:
    by_task[r["task"]][r["arm"]] = r
arms = ["octos", "pi"]
num = lambda x: float(x) if x not in ("", None) else 0.0
started = lambda r: num(r["requests"]) > 0
excluded = sorted(t for t, a in by_task.items() if not all(started(a[x]) for x in arms))
paired = sorted(t for t in by_task if t not in excluded)
passed = lambda r: r["passed"] == "True"

def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)

def mcnemar_exact(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

print(f"tasks: {len(by_task)}, excluded (an arm never started): {', '.join(excluded)}, paired: {len(paired)}\n")
table = defaultdict(list)
for arm in arms:
    rs = [by_task[t][arm] for t in paired]; n = len(rs); k = sum(map(passed, rs))
    lo, hi = wilson(k, n)
    req = [num(r["requests"]) for r in rs]; inp = [num(r["inp"]) for r in rs]; out = [num(r["out"]) for r in rs]
    wall = [num(r["wall"]) for r in rs]; mp = [num(r["max_prompt"]) for r in rs]
    cls = Counter(r["cls"] for r in rs)
    table["Passed"].append(f"{k}/{n} ({100 * k / n:.1f}%)")
    table["95% CI (Wilson)"].append(f"{100 * lo:.1f}–{100 * hi:.1f}%")
    table["Wall time per task, mean / median (s)"].append(f"{st.mean(wall):.0f} / {st.median(wall):.0f}")
    table["Finished before the time limit"].append(str(sum(w < 3599 for w in wall)))
    table["Requests per task, mean / median"].append(f"{st.mean(req):.0f} / {st.median(req):.0f}")
    table["Requests, total"].append(f"{sum(req):,.0f}")
    table["Input tokens per task, mean / median"].append(f"{st.mean(inp) / 1e6:.2f}M / {st.median(inp) / 1e6:.2f}M")
    table["Input tokens, total"].append(f"{sum(inp) / 1e6:,.1f}M")
    table["Output tokens per task, mean / median"].append(f"{st.mean(out):,.0f} / {st.median(out):,.0f}")
    table["Output tokens, total"].append(f"{sum(out) / 1e6:.2f}M")
    table["Mean input / output tokens per request"].append(f"{sum(inp) / sum(req):,.0f} / {sum(out) / sum(req):,.0f}")
    table["Largest single request input, median / max"].append(f"{st.median(mp):,.0f} / {max(mp):,.0f}")
    table["Tasks with a request above 131,072 input tokens"].append(str(sum(m > 131072 for m in mp)))
    table["Requests retried by the proxy, then succeeded"].append(f"{sum(num(r['retries']) for r in rs):.0f}")
    table["Outcome: timed out"].append(str(cls["fail_timeout"]))
    table["Outcome: finished, wrong answer"].append(str(cls["fail_wrong_answer"]))
    table["Outcome: agent exited with an error"].append(str(cls["fail_agent_exit_nonzero"]))
b = sum(passed(by_task[t]["octos"]) and not passed(by_task[t]["pi"]) for t in paired)
c = sum(passed(by_task[t]["pi"]) and not passed(by_task[t]["octos"]) for t in paired)
print("| | octos --minimal | pi |\n|---|---:|---:|")
for k, v in table.items(): print(f"| {k} | " + " | ".join(v) + " |")
print(f"\npaired: octos only {b}, pi only {c}, exact McNemar p = {mcnemar_exact(b, c):.3f}")
