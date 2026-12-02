"""Frontier-CS workflow A/B report: each task's scores, each arm's mean score, and the paired comparison.

usage: lbwf_fcs_report.py --a <job>[,<job>...] --b <job>[,<job>...] [--json]
A trial's reward is the judge's score / 100: the share of test cases passed, with partial credit from the special
judge. The judge's verdict and passed cases come from verifier/judge_result.json (written by the localized
evaluate.py; see fcs_localize.py). A trial lost before any model call (an exception and no call) is left out, and
listed, and so is a trial the model provider refused for lack of balance (HTTP 402): the account stopped it, not the
agent. A trial with no reward (verifier never ran) counts as 0, as the task's own fallback writes.
The paired comparison takes each task's mean score in each arm: it counts the tasks where B is ahead, behind or
level (within 1 point), and gives the mean of B − A over the tasks with a bootstrap 95% interval.
Per-trial model calls, time, cost and workflow use come from lbwf_report2.py, beside this script.
"""
import glob
import json
import os
import random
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


def judge_facts(t):
    """The judge's verdict and passed/total cases; Nones when the verifier left no judge result."""
    try:
        with open(os.path.join(t, "verifier", "judge_result.json")) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None, None, None
    raw = d.get("raw_result") or {}
    cases = raw.get("cases") or []
    verdict = raw.get("result") or d.get("status")
    if not isinstance(cases, list) or not cases:
        return verdict, None, None
    return verdict, sum(1 for c in cases if isinstance(c, dict) and c.get("ok")), len(cases)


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
        r["verdict"], r["passed"], r["cases"] = judge_facts(t)
        r["score"] = 100.0 * float(r["reward"]) if r.get("reward") is not None else 0.0
        r["task_short"] = os.path.basename(t).split("__")[0].replace("frontier-cs-", "p")
        r["took_over"] = bool(r.get("workflow_calls_at"))
        kept.append(r)
    return kept, lost


def shown(r):
    """A trial's score for the table, with T for a trial stopped at its time limit."""
    s = f"{r['score']:.0f}"
    if r.get("exception") == "AgentTimeoutError":
        s += "T"
    return s


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


A, LA = collect(arg("--a"))
B, LB = collect(arg("--b"))
if "--json" in sys.argv:
    for arm, rows in (("A", A), ("B", B)):
        for r in rows:
            print(json.dumps({"arm": arm, **{k: r.get(k) for k in (
                "trial", "score", "verdict", "passed", "cases", "exception", "model_calls", "agent_execution_s",
                "cost_board", "workflow_calls_at", "workflow_run_s", "workflow_jobs")}}))
    sys.exit(0)

print(f"A: {','.join(arg('--a'))}\nB: {','.join(arg('--b'))}\n")
print("| arm | trials | mean score | scored > 0 | full marks | timeouts | calls | agent s | cost $ | total $ | takeovers |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for arm, rows in (("A", A), ("B", B)):
    s = [r["score"] for r in rows]
    print(f"| {arm} | {len(rows)} | {mean(s):.1f} | {sum(x > 0 for x in s)}/{len(s)} | "
          f"{sum(x >= 99.995 for x in s)}/{len(s)} | {sum(1 for r in rows if r.get('exception') == 'AgentTimeoutError')} | "
          f"{mean([r.get('model_calls') for r in rows]):.1f} | {mean([r.get('agent_execution_s') for r in rows]):.0f} | "
          f"{mean([r.get('cost_board') for r in rows]):.4f} | {sum(r.get('cost_board') or 0 for r in rows):.2f} | "
          f"{sum(r['took_over'] for r in rows)}/{len(rows)} |")

tasks = sorted({r["task_short"] for r in A} | {r["task_short"] for r in B}, key=lambda s: int(s[1:]))
print("\n| task | A scores | B scores | B takeovers | B workflow runs, jobs |")
print("|---|---|---|---|---|")
pairs = []
for t in tasks:
    a = [r for r in A if r["task_short"] == t]
    b = [r for r in B if r["task_short"] == t]
    runs = ", ".join(f"{len(r.get('workflow_runs') or [])}r/{r.get('workflow_jobs') or 0}j" for r in b if r["took_over"])
    print(f"| {t} | {', '.join(shown(r) for r in a)} | {', '.join(shown(r) for r in b)} | "
          f"{sum(r['took_over'] for r in b)}/{len(b)} | {runs} |")
    if a and b:
        pairs.append(mean([r["score"] for r in b]) - mean([r["score"] for r in a]))

if pairs:
    rng = random.Random(1)
    boots = sorted(mean([rng.choice(pairs) for _ in pairs]) for _ in range(4000))
    print(f"\npaired over {len(pairs)} tasks: B ahead {sum(d > 1 for d in pairs)}, behind {sum(d < -1 for d in pairs)}, "
          f"level {sum(abs(d) <= 1 for d in pairs)}; mean B − A {mean(pairs):+.1f} points "
          f"(bootstrap 95% {boots[int(0.025 * len(boots))]:+.1f} to {boots[int(0.975 * len(boots)) - 1]:+.1f})")
for arm, lost in (("A", LA), ("B", LB)):
    for t, why in lost:
        print(f"left out ({arm}): {os.path.basename(t)} {why}")
