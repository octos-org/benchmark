"""Compare harnesses run on the same Harbor tasks: score, attempts, time, tokens and cost, and paired differences.

usage: cc_compare.py --bench algotune|frontiercs --arm NAME=job[,job...] --arm NAME=job[,job...] [...] [--json]
Works for any Harbor agent: it reads only result.json, verifier/reward.txt and the agent's own log files.
- Reward: result.json's verifier reward, else verifier/reward.txt.
  - AlgoTune: the reward is the speedup over the reference solver (1.0 when slower or invalid); a crashed verifier
    (reward 0) counts as 1.0 and is marked E. An arm's score is the harmonic mean of its trials' speedups.
  - Frontier-CS: the reward is the judge's score / 100; an arm's score is the mean of 100 x reward.
- Left out, and listed: a trial whose agent log shows the provider refusing for lack of balance (HTTP 402), and a
  trial that ended in an exception before using any tokens (infrastructure). A trial with no reward counts as 0
  (Frontier-CS) or 1.0 (AlgoTune), as the tasks' own fallbacks do.
- Tokens come from result.json (input includes cached input). Cost is priced at DeepSeek's off-peak list price for
  deepseek-flash ($0.15 per million uncached input, $0.003 cached, $0.60 output) and at the Harness Leaderboard's
  ($0.20, $0.006, $0.60), so arms run at different hours compare fairly.
- Paired comparison against the first arm, over the tasks both have: each task's mean (log speedup for AlgoTune,
  score for Frontier-CS), the tasks ahead / behind / level, and a bootstrap 95% interval over tasks.
"""
import glob
import json
import math
import os
import random
import re
import sys
from datetime import datetime

PRICES = {"official": (0.15, 0.003, 0.60), "board": (0.20, 0.006, 0.60)}
REFUSED = re.compile(r"Insufficient Balance|HTTP 402|API Error: 402|status code 402|\"status\":\s*402")


def args():
    bench, arms, as_json = None, [], False
    a = sys.argv[1:]
    i = 0
    while i < len(a):
        if a[i] == "--bench":
            bench = a[i + 1]; i += 2
        elif a[i] == "--arm":
            name, jobs = a[i + 1].split("=", 1)
            arms.append((name, [j for j in jobs.split(",") if j])); i += 2
        elif a[i] == "--json":
            as_json = True; i += 1
        else:
            sys.exit(__doc__)
    if bench not in ("algotune", "frontiercs") or len(arms) < 1:
        sys.exit(__doc__)
    return bench, arms, as_json


def ts(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def refused_at(t):
    """The first agent-log line that shows the provider refusing for lack of balance, or None."""
    for p in sorted(glob.glob(os.path.join(t, "agent", "*.log")) + glob.glob(os.path.join(t, "agent", "*.txt"))):
        try:
            with open(p, errors="replace") as f:
                for line in f:
                    if REFUSED.search(line):
                        return os.path.basename(p) + ": " + line.strip()[:120]
        except OSError:
            pass
    return None


def reward_of(t, r):
    rw = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    if rw is not None:
        return float(rw)
    try:
        with open(os.path.join(t, "verifier", "reward.txt")) as f:
            return float(f.read().strip())
    except (OSError, ValueError):
        return None


def trial(t, bench):
    with open(os.path.join(t, "result.json")) as f:
        r = json.load(f)
    ar = r.get("agent_result") or {}
    ae = r.get("agent_execution") or {}
    start, end = ts(ae.get("started_at")), ts(ae.get("finished_at"))
    inp, hit, out = (ar.get("n_input_tokens") or 0), (ar.get("n_cache_tokens") or 0), (ar.get("n_output_tokens") or 0)
    d = {
        "trial": os.path.basename(t),
        "task": re.sub(r"^(algotune-|frontier-cs-)", "", os.path.basename(t).split("__")[0]),
        "exception": (r.get("exception_info") or {}).get("exception_type"),
        "reward": reward_of(t, r),
        "agent_s": (end - start).total_seconds() if start and end else None,
        "tokens": (inp, hit, out),
    }
    for k, (miss_p, hit_p, out_p) in PRICES.items():
        d["cost_" + k] = ((inp - hit) * miss_p + hit * hit_p + out * out_p) / 1e6
    if bench == "algotune":
        rw = d["reward"]
        d["crashed"] = rw is not None and rw <= 0.0
        d["value"] = rw if rw is not None and rw > 0.0 else 1.0
    else:
        d["value"] = 100.0 * (d["reward"] or 0.0)
    return d


def collect(jobs, bench):
    kept, lost = [], []
    for job in jobs:
        for t in sorted(glob.glob(os.path.join(job, "*__*"))):
            if not os.path.isfile(os.path.join(t, "result.json")):
                continue
            d = trial(t, bench)
            why = refused_at(t)
            if why:
                lost.append((d["trial"], "provider refused (HTTP 402): " + why))
            elif d["exception"] and not sum(d["tokens"]):
                lost.append((d["trial"], "no tokens used: " + d["exception"]))
            else:
                kept.append(d)
    return kept, lost


def hmean(xs):
    return len(xs) / sum(1.0 / x for x in xs) if xs else float("nan")


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def score(rows, bench):
    vals = [r["value"] for r in rows]
    return hmean(vals) if bench == "algotune" else mean(vals)


def per_task(rows, bench):
    by = {}
    for r in rows:
        by.setdefault(r["task"], []).append(r["value"])
    if bench == "algotune":
        return {k: mean([math.log(v) for v in vs]) for k, vs in by.items()}
    return {k: mean(vs) for k, vs in by.items()}


def paired(base, other, bench, n_boot=10000, seed=20261130):
    tasks = sorted(set(base) & set(other))
    diffs = [other[k] - base[k] for k in tasks]
    level = 0.02 if bench == "algotune" else 1.0
    if bench == "algotune":
        cmp = [math.exp(x) - 1 for x in diffs]
        ahead = sum(c > level for c in cmp); behind = sum(c < -level for c in cmp)
    else:
        ahead = sum(x > level for x in diffs); behind = sum(x < -level for x in diffs)
    rnd = random.Random(seed)
    boots = sorted(mean([rnd.choice(diffs) for _ in diffs]) for _ in range(n_boot)) if diffs else []
    lo, hi = (boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]) if boots else (float("nan"),) * 2
    m = mean(diffs)
    if bench == "algotune":
        m, lo, hi = math.exp(m), math.exp(lo), math.exp(hi)
    return {"tasks": len(tasks), "ahead": ahead, "behind": behind, "level": len(tasks) - ahead - behind, "effect": m, "lo": lo, "hi": hi}


def main():
    bench, arms, as_json = args()
    res = {}
    for name, jobs in arms:
        kept, lost = collect(jobs, bench)
        res[name] = {"kept": kept, "lost": lost}
    if as_json:
        json.dump(res, sys.stdout, indent=1, default=str)
        return
    unit = "AlgoTune score (harmonic mean speedup)" if bench == "algotune" else "mean score (0-100)"
    print(f"## {bench}: {unit}\n")
    print("| arm | trials | lost | score | timeouts | E | agent min | M input | cached | out K | $ official | $ board |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, _ in arms:
        k = res[name]["kept"]
        if not k:
            print(f"| {name} | 0 | {len(res[name]['lost'])} | | | | | | | | | |")
            continue
        tok = [sum(r["tokens"][:1]) for r in k]
        hit = sum(r["tokens"][1] for r in k) / max(1, sum(r["tokens"][0] for r in k))
        print(f"| {name} | {len(k)} | {len(res[name]['lost'])} | {score(k, bench):.3f} | "
              f"{sum(r['exception'] == 'AgentTimeoutError' for r in k)} | {sum(bool(r.get('crashed')) for r in k)} | "
              f"{mean([r['agent_s'] / 60 for r in k if r['agent_s']]):.1f} | {mean(tok) / 1e6:.2f} | {100 * hit:.0f}% | "
              f"{mean([r['tokens'][2] for r in k]) / 1e3:.1f} | {mean([r['cost_official'] for r in k]):.4f} | {mean([r['cost_board'] for r in k]):.4f} |")
    base_name = arms[0][0]
    base = per_task(res[base_name]["kept"], bench)
    if len(arms) > 1:
        print(f"\nPaired against {base_name} (per-task means; " + ("ratio of geometric means" if bench == "algotune" else "difference in points") + ", bootstrap 95% over tasks):")
        for name, _ in arms[1:]:
            p = paired(base, per_task(res[name]["kept"], bench), bench)
            print(f"- {name}: {p['tasks']} tasks, ahead {p['ahead']}, behind {p['behind']}, level {p['level']}; "
                  f"effect {p['effect']:.3f} (95% {p['lo']:.3f} to {p['hi']:.3f})")
    tasks = sorted(set().union(*[per_task(res[n]["kept"], bench).keys() for n, _ in arms]), key=lambda x: (len(x), x))
    print("\n| task | " + " | ".join(n for n, _ in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for task in tasks:
        cells = []
        for name, _ in arms:
            rows = [r for r in res[name]["kept"] if r["task"] == task]
            cells.append(" ".join((f"{r['value']:.2f}" if bench == "algotune" else f"{r['value']:.0f}") + ("T" if r["exception"] == "AgentTimeoutError" else "") + ("E" if r.get("crashed") else "") for r in rows) or "–")
        print(f"| {task} | " + " | ".join(cells) + " |")
    for name, _ in arms:
        for t, why in res[name]["lost"]:
            print(f"lost {name} {t}: {why}")


main()
