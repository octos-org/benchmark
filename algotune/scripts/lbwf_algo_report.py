"""AlgoTune workflow A/B report: each task's speedups, each arm's AlgoTune score, and the paired comparison.

usage: lbwf_algo_report.py --a <job>[,<job>...] --b <job>[,<job>...] [--json]
A trial's reward is its speedup over the reference solver; the verifier writes 1.0 when the solver is slower or gives
an invalid answer. A trial lost before any model call (an exception and no call) is left out, and listed, and so is
a trial the model provider refused for lack of balance (HTTP 402): the account stopped it, not the agent. A verifier
that crashed (reward 0, e.g. a numba cache=True left by the agent's own tests breaks the verifier's import of
`solver`) counts as 1.0 like any failed answer, and is marked E.
An arm's AlgoTune score is the harmonic mean of its trials' speedups, as the AlgoTune paper and Epoch AI report it;
the geometric mean, the share of trials faster than the reference and the share with valid answers are beside it.
The paired comparison takes each task's mean log speedup in each arm: it counts the tasks where B is ahead, behind
or level (within 2%), and gives the geometric mean of B/A over the tasks with a bootstrap 95% interval.
Per-trial model calls, time, cost and workflow use come from lbwf_report2.py, beside this script.
"""
import glob
import json
import math
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def arg(name):
    i = sys.argv.index(name)
    return [j for j in sys.argv[i + 1].split(",") if j]


def trial_dirs(jobs):
    for job in jobs:
        for t in sorted(glob.glob(os.path.join(job, "*__*"))):
            if os.path.isfile(os.path.join(t, "result.json")):
                yield t


def verifier_facts(t):
    """The raw speedup and whether every answer was valid, from the verifier's log (AlgoTune's tests write no
    ctrf.json). None when the verifier left no log or printed no speedup."""
    try:
        text = open(os.path.join(t, "verifier", "test-stdout.txt"), errors="replace").read()
    except OSError:
        return None, None
    m = re.search(r"Raw Speedup:\s*([0-9.]+)", text)
    raw = float(m.group(1)) if m else None
    if "Invalid solution detected" in text or "Solver file not found" in text:
        return raw, False
    return raw, (True if raw else None)


def provider_refused(t):
    """When the model provider first refused a call for lack of balance (HTTP 402), from the agent's log; None when
    it never did."""
    try:
        with open(os.path.join(t, "agent", "octos.stderr.log"), errors="replace") as f:
            for line in f:
                if "Insufficient Balance" in line or "HTTP 402" in line:
                    return line[:19]
    except OSError:
        pass
    return None


def collect(jobs):
    kept, lost = [], []
    for t in trial_dirs(jobs):
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "lbwf_report2.py"), t, "--json"],
                           capture_output=True, text=True)
        try:
            r = json.loads(p.stdout)
        except ValueError:
            lost.append((t, "report failed: " + p.stderr.strip()[-200:]))
            continue
        if r.get("exception") and not r.get("model_calls"):
            lost.append((t, r.get("exception")))
            continue
        refused = provider_refused(t)
        if refused:
            lost.append((t, f"model provider out of balance (HTTP 402) from {refused}, after {r.get('model_calls')} calls"))
            continue
        r["raw_speedup"], r["valid"] = verifier_facts(t)
        reward = float(r["reward"]) if r.get("reward") is not None else None
        r["crashed"] = reward is not None and reward <= 0.0
        if r["crashed"]:
            r["valid"] = False
        r["speedup"] = reward if reward is not None and reward > 0.0 else 1.0
        r["task_short"] = os.path.basename(t).split("__")[0].replace("algotune-", "")
        r["took_over"] = bool(r.get("workflow_calls_at"))
        kept.append(r)
    return kept, lost


def shown(r):
    """A trial's speedup for the table: ✗ marks invalid answers, a raw speedup below 1 is given in brackets
    (the verifier scores both 1.0), T marks a trial stopped at its time limit."""
    s = f"{r['speedup']:.2f}"
    if r.get("crashed"):
        s += "E"
    elif r["valid"] is False:
        s += "✗"
    elif r.get("raw_speedup") is not None and r["raw_speedup"] < 1.0:
        s += f"({r['raw_speedup']:.2f})"
    if r.get("exception") == "AgentTimeoutError":
        s += "T"
    return s


def hmean(xs):
    return len(xs) / sum(1 / x for x in xs) if xs else float("nan")


def gmean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else float("nan")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


A, LA = collect(arg("--a"))
B, LB = collect(arg("--b"))
if "--json" in sys.argv:
    for arm, rows in (("A", A), ("B", B)):
        for r in rows:
            print(json.dumps({"arm": arm, **{k: r.get(k) for k in (
                "trial", "speedup", "raw_speedup", "valid", "crashed", "exception", "model_calls", "agent_execution_s",
                "cost_board", "workflow_calls_at", "workflow_run_s", "workflow_jobs")}}))
    sys.exit(0)

print(f"A: {','.join(arg('--a'))}\nB: {','.join(arg('--b'))}\n")
print("| arm | trials | AlgoTune score (harmonic) | geometric | faster than ref | valid | verifier errors | timeouts | calls | agent s | cost $ | total $ | takeovers |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for arm, rows in (("A", A), ("B", B)):
    s = [r["speedup"] for r in rows]
    print(f"| {arm} | {len(rows)} | {hmean(s):.3f} | {gmean(s):.3f} | {sum(x > 1.0001 for x in s)}/{len(s)} | "
          f"{sum(1 for r in rows if r['valid'])}/{len(rows)} | {sum(1 for r in rows if r['crashed'])} | "
          f"{sum(1 for r in rows if r.get('exception') == 'AgentTimeoutError')} | "
          f"{mean([r.get('model_calls') for r in rows]):.1f} | {mean([r.get('agent_execution_s') for r in rows]):.0f} | "
          f"{mean([r.get('cost_board') for r in rows]):.4f} | {sum(r.get('cost_board') or 0 for r in rows):.2f} | "
          f"{sum(r['took_over'] for r in rows)}/{len(rows)} |")

tasks = sorted({r["task_short"] for r in A} | {r["task_short"] for r in B})
print("\n| task | A speedups | B speedups | B takeovers | B workflow runs, jobs |")
print("|---|---|---|---|---|")
pairs = []
for t in tasks:
    a = [r for r in A if r["task_short"] == t]
    b = [r for r in B if r["task_short"] == t]
    fa = ", ".join(shown(r) for r in a)
    fb = ", ".join(shown(r) for r in b)
    runs = ", ".join(f"{len(r.get('workflow_runs') or [])}r/{r.get('workflow_jobs') or 0}j" for r in b if r["took_over"])
    print(f"| {t} | {fa} | {fb} | {sum(r['took_over'] for r in b)}/{len(b)} | {runs} |")
    if a and b:
        pairs.append(mean([math.log(r["speedup"]) for r in b]) - mean([math.log(r["speedup"]) for r in a]))

if pairs:
    lv = math.log(1.02)
    rng = random.Random(1)
    boots = sorted(math.exp(mean([rng.choice(pairs) for _ in pairs])) for _ in range(4000))
    print(f"\npaired over {len(pairs)} tasks: B ahead {sum(d > lv for d in pairs)}, behind {sum(d < -lv for d in pairs)}, "
          f"level {sum(abs(d) <= lv for d in pairs)}; geometric mean of B/A {math.exp(mean(pairs)):.3f} "
          f"(bootstrap 95% {boots[int(0.025 * len(boots))]:.3f}–{boots[int(0.975 * len(boots)) - 1]:.3f})")
for arm, lost in (("A", LA), ("B", LB)):
    for t, why in lost:
        print(f"left out ({arm}): {os.path.basename(t)} {why}")
