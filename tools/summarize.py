#!/usr/bin/env python3
"""Recompute the headline tables in README.md from the per-trial CSVs in */results/.

usage: python3 tools/summarize.py            (run from the repository root)

Rules, the same as the reports the numbers first came from:
- Terminal-Bench 2.1: a task counts its first three scored attempts (pass or fail) by start time; infra
  trials (the harness or the network failed before the agent could work) are left out and were rerun.
- AlgoTune: an arm's score is the harmonic mean of its trials' speedups (1.0 when slower, invalid or
  crashed). "adjusted" also counts trials that cached answers across the verifier's repeats as 1.0.
- Frontier-CS: an arm's score is the mean of 100 x the judge's score.
- AlgoTune and Frontier-CS leave out trials lost to an exhausted API balance (HTTP 402) or lost before the
  agent used any tokens.
- Cost is the Harness Leaderboard's price for DeepSeek V4.1 Flash: $0.20 per million uncached input
  tokens, $0.006 cached, $0.60 output.
- Paired comparisons (AlgoTune and Frontier-CS) are the same as tools/cc_compare.py's: each task's mean
  (log speedup for AlgoTune, score for Frontier-CS) over the tasks both arms have, with a bootstrap 95%
  interval over tasks. AlgoTune comparisons count answer-caching trials as 1.0.
"""
import csv
import math
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def rows(bench_dir, *jobs):
    out = []
    for job in jobs:
        with open(ROOT / bench_dir / "results" / f"{job}.csv", newline="") as f:
            out.extend(csv.DictReader(f))
    return out


def num(v):
    return None if v in ("", None) else float(v)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def tb_scored(trials, first=3):
    by = defaultdict(list)
    for t in trials:
        if t["status"] in ("pass", "fail"):
            by[t["task"]].append(t)
    kept = []
    for ts in by.values():
        kept.extend(sorted(ts, key=lambda t: t["started_at"])[:first] if first else ts)
    return kept


def tb_line(name, trials, first=3):
    s = tb_scored(trials, first)
    p = sum(t["status"] == "pass" for t in s)
    calls = mean(num(t["llm_calls"]) for t in s)
    cost = mean(num(t["cost_board_usd"]) for t in s)
    secs = mean(num(t["agent_seconds"]) for t in s)
    print(f"  {name:34} {p:3}/{len(s):3} = {100 * p / len(s):5.1f}%   calls {calls:5.1f}   "
          f"${cost:.4f}/trial   {secs:6.0f} s")
    return s


def boot_diff(a, b, n=4000, seed=7):
    """Pass-rate difference b - a over the tasks both have, with a two-stage bootstrap: resample tasks,
    then trials within each task."""
    pa, pb = defaultdict(list), defaultdict(list)
    for t in a:
        pa[t["task"]].append(t["status"] == "pass")
    for t in b:
        pb[t["task"]].append(t["status"] == "pass")
    tasks = sorted(set(pa) & set(pb))
    rng, diffs = random.Random(seed), []
    for _ in range(n):
        d = []
        for k in (rng.choice(tasks) for _ in tasks):
            d.append(mean([rng.choice(pb[k]) for _ in pb[k]]) - mean([rng.choice(pa[k]) for _ in pa[k]]))
        diffs.append(mean(d))
    diffs.sort()
    return mean([mean(pb[k]) - mean(pa[k]) for k in tasks]), diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


def scored(trials):
    return [t for t in trials if t["status"] == "scored"]


def hmean(xs):
    return len(xs) / sum(1.0 / x for x in xs)


def adjusted(t):
    return 1.0 if t["answer_cached"] == "True" else num(t["score"])


def paired(base, other, bench, n_boot=10000, seed=20261130):
    """other - base over the tasks both have, as in tools/cc_compare.py. AlgoTune: ratio of per-task geometric
    means; Frontier-CS: difference in points. Returns (effect, low, high, tasks ahead, tasks behind)."""
    def per_task(trials):
        by = defaultdict(list)
        for t in scored(trials):
            v = adjusted(t) if bench == "algotune" else num(t["score"])
            by[t["task"]].append(math.log(v) if bench == "algotune" else v)
        return {k: mean(vs) for k, vs in by.items()}
    pa, pb = per_task(base), per_task(other)
    diffs = [pb[k] - pa[k] for k in sorted(set(pa) & set(pb))]
    if bench == "algotune":
        ahead, behind = sum(math.exp(d) - 1 > 0.02 for d in diffs), sum(math.exp(d) - 1 < -0.02 for d in diffs)
    else:
        ahead, behind = sum(d > 1.0 for d in diffs), sum(d < -1.0 for d in diffs)
    rnd = random.Random(seed)
    boots = sorted(mean([rnd.choice(diffs) for _ in diffs]) for _ in range(n_boot))
    m, lo, hi = mean(diffs), boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]
    if bench == "algotune":
        m, lo, hi = math.exp(m), math.exp(lo), math.exp(hi)
    return m, lo, hi, ahead, behind


def paired_line(name, base, other, bench):
    m, lo, hi, ahead, behind = paired(base, other, bench)
    if bench == "algotune":
        print(f"  {name:34} {m:.2f}x   (95% {lo:.2f} to {hi:.2f})   faster on {ahead} tasks, slower on {behind}")
    else:
        print(f"  {name:34} {m:+.1f} points   (95% {lo:+.1f} to {hi:+.1f})   ahead on {ahead} tasks, behind on {behind}")


def algo_line(name, trials):
    s = scored(trials)
    raw = [num(t["score"]) for t in s]
    adj = [adjusted(t) for t in s]
    print(f"  {name:34} {len(s):2} trials   harmonic {hmean(raw):.3f}   adjusted {hmean(adj):.3f}   "
          f"cached {sum(t['answer_cached'] == 'True' for t in s)}   ${mean(num(t['cost_board_usd']) for t in s):.4f}/trial")


def fcs_line(name, trials):
    s = scored(trials)
    print(f"  {name:34} {len(s):2} trials   mean {mean(num(t['score']) for t in s):5.1f}   "
          f"scored>0 {sum(num(t['score']) > 0 for t in s):2}   timeouts {sum(t['timeout'] == 'True' for t in s):2}   "
          f"workflow runs in {sum((num(t['workflow_script_calls']) or 0) > 0 for t in s):2}   "
          f"${mean(num(t['cost_board_usd']) for t in s):.4f}/trial")


def main():
    tb = "terminal-bench-2.1"
    print("Terminal-Bench 2.1, 87 tasks x 3 (board replica)")
    tb_line("Nov 23, build B", rows(tb, "octos-tb21-low-bk3-20261123-0700", "octos-tb21-low-bk3fix-20261123-0707"))
    tb_line("Nov 23, build C", rows(tb, "octos-tb21-low-ck3-20261123-0920", "octos-tb21-low-ck3fix1-20261123-1223",
                                    "octos-tb21-low-ck3fix2-20261123-1223", "octos-tb21-low-ck3fix3-20261123-1223"))
    m = tb_line("Dec 1, main (M)", rows(tb, "tb21-full-m-20261201-0728"))
    s23 = tb_line("Dec 1, M + steps 2 and 3", rows(tb, "tb21-full-s23-20261201-0728"))
    d, lo, hi = boot_diff(m, s23)
    print(f"  difference {100 * d:+.1f} points (95% {100 * lo:+.1f} to {100 * hi:+.1f}, task bootstrap)")

    wf = "workflow-ab"
    print("\nWorkflow tool A/B on Terminal-Bench tasks (A = Octos, B = Octos + workflow_script)")
    for label, a_jobs, b_jobs in (
        ("overfull-hbox, ab1-ab4", [f"lb-workflow-01-ab{i}-a-20261125-{t}" for i, t in ((1, "0253"), (2, "0314"), (3, "0341"), (4, "0406"))],
         [f"lb-workflow-01-ab{i}-b-20261125-{t}" for i, t in ((1, "0253"), (2, "0314"), (3, "0341"), (4, "0406"))]),
        ("4 hard tasks, m1", ["lbwf-m1-a-20261125-0517"], ["lbwf-m1-b-20261125-0517", "lbwf-m1-b2-20261125-0530"]),
        ("5 tasks, reviewed code", ["lbwf-r25-a-20261129-0808", "lbwf-r25u-a-20261129-0844"],
         ["lbwf-r25-b-20261129-0808", "lbwf-r25u-b-20261129-0844"]),
    ):
        print(f" {label}")
        tb_line("A", rows(wf, *a_jobs), first=None)
        tb_line("B", rows(wf, *b_jobs), first=None)

    fc = "frontier-cs"
    print("\nFrontier-CS, 20 problems x 2, 30 min per trial")
    f = {
        "2 CPUs": (rows(fc, "lbwf-fcs20-a-20261129-2150", "lbwf-fcs20r-a-k2-20261130-0046", "lbwf-fcs20r-a-k1-20261130-0046"),
                   rows(fc, "lbwf-fcs20-b-20261129-2150", "lbwf-fcs20r-b-k2-20261130-0046", "lbwf-fcs20r-b-k1-20261130-0046"), None),
        "8 CPUs, web on": (rows(fc, "lbwf-fcs8-a-20261130-0058"), rows(fc, "lbwf-fcs8-b-20261130-0058"),
                           rows(fc, "cc-fcs8-20261130-0459")),
        "8 CPUs, web off": (rows(fc, "off-fcs8-a-20261130-0857", "off-fcs8-a2-20261130-2110"),
                            rows(fc, "off-fcs8-b-20261130-0857", "off-fcs8-b2-20261130-2110"),
                            rows(fc, "off-fcs8-cc-20261130-0857")),
    }
    for label, (a, b, cc) in f.items():
        fcs_line(f"{label}, Octos A", a)
        fcs_line(f"{label}, Octos B", b)
        if cc:
            fcs_line(f"{label}, Claude Code", cc)
    print(" paired by task")
    for label, (a, b, cc) in f.items():
        paired_line(f"{label}, B - A", a, b, "frontiercs")
        if cc:
            paired_line(f"{label}, Claude Code - A", a, cc, "frontiercs")

    al = "algotune"
    print("\nAlgoTune, 20 tasks x 2, speedup over the reference solver")
    g = {
        "web on": (rows(al, "lbwf-algo20-a-20261129-2101"), rows(al, "lbwf-algo20-b-20261129-2101"),
                   rows(al, "cc-algo20-20261130-0459")),
        "web off": (rows(al, "off-algo20-a-20261130-1439"), rows(al, "off-algo20-b-20261130-1439"),
                    rows(al, "off-algo20-cc-20261130-1439")),
    }
    for label, (a, b, cc) in g.items():
        algo_line(f"{label}, Octos A", a)
        algo_line(f"{label}, Octos B", b)
        algo_line(f"{label}, Claude Code", cc)
    print(" paired by task, answer caching counted as 1.0")
    for label, (a, b, cc) in g.items():
        paired_line(f"{label}, B / A", a, b, "algotune")
        paired_line(f"{label}, Claude Code / A", a, cc, "algotune")


if __name__ == "__main__":
    main()
