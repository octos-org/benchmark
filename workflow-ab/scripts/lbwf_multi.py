"""Per-task A/B table of workflow jobs: arm A (switch off) against arm B (switch on), same binary.

usage: lbwf_multi.py <job dir A>[,<more A>] <job dir B>[,<more B>] [--rows]
Trials the infrastructure lost before the agent ran (an exception and no model call) are left out and listed.
Per task and arm: passes, model calls (mean, median), agent seconds, board cost, sleep polls; for B also
the takeovers (first `workflow_script` run), how each came about (from the system-prompt rule, or after a
[WORKFLOW] note), the calls spent after it and what the runs did. For A, the replayed watch
(lbwf_scan.py) says in how many trials the repetition or wait note would have fired.
"""
import collections, glob, importlib.util, json, statistics as st, subprocess, sys

here = __file__.rsplit("/", 1)[0]
spec = importlib.util.spec_from_file_location("lbwf_scan_mod", here + "/lbwf_scan.py")
argv, sys.argv = sys.argv, [sys.argv[0]]
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)
sys.argv = argv


def run(script, t):
    out = subprocess.run([sys.executable, f"{here}/{script}", t, "--json"], capture_output=True, text=True, timeout=600)
    return json.loads(out.stdout)


def note_before_takeover(t, first_call):
    """True when a [WORKFLOW] note reached the model before its first workflow_script call."""
    f = (glob.glob(t + "/agent/octos-home/users/*/sessions/default.jsonl") or [None])[0]
    if not f or first_call is None:
        return None
    calls = 0
    for line in open(f, errors="replace"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("role") == "assistant" and d.get("tool_calls"):
            calls += 1
            if calls >= first_call:
                return False
        if d.get("role") == "tool" and "[WORKFLOW] " in json.dumps(d.get("content"), ensure_ascii=False):
            return True
    return False


LOST = []


def rows(jobs):
    out = []
    for t in sorted(t for job in jobs.split(",") for t in glob.glob(job.rstrip("/") + "/*__*")):
        try:
            r = run("lbwf_report2.py", t)
        except Exception as e:
            print(f"  (no report for {t}: {str(e)[:80]})", file=sys.stderr)
            continue
        r["task"] = r.get("task") or r["trial"].rsplit("__", 1)[0]
        if r.get("exception") and not r.get("model_calls"):
            LOST.append(f"{t}: {r['exception']}")
            continue
        r["scan"] = scan.trial(t)
        r["tk"] = run("lbwf_takeover.py", t)
        r["via_note"] = note_before_takeover(t, r["tk"].get("first_workflow_call"))
        out.append(r)
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else float("nan")


A, B = rows(argv[1]), rows(argv[2])
by = collections.defaultdict(lambda: {"a": [], "b": []})
for r in A:
    by[r["task"]]["a"].append(r)
for r in B:
    by[r["task"]]["b"].append(r)

print(f"A: {argv[1]} (switch={A[0]['workflow_switch'] if A else None}, bin {A[0]['bin_sha'] if A else None})")
print(f"B: {argv[2]} (switch={B[0]['workflow_switch'] if B else None}, bin {B[0]['bin_sha'] if B else None})")
print()
print("| task | arm | pass | calls mean (median) | agent s | cost $ | sleep polls | takeovers | after takeover |")
print("|---|---|---|---|---|---|---|---|---|")
total = {"a": [], "b": []}
for task in sorted(by):
    for arm in ("a", "b"):
        rs = by[task][arm]
        total[arm] += rs
        if not rs:
            continue
        ok = sum(1 for r in rs if r["reward"] == 1.0)
        calls = [r["model_calls"] for r in rs]
        polls = sum(r["tk"].get("sleep_polls_total", 0) for r in rs)
        if arm == "a":
            rep = sum(1 for r in rs if r["scan"]["rep_at"])
            wait = sum(1 for r in rs if r["scan"]["wait_at"])
            tk, after = f"(would note: rep {rep}, wait {wait})", ""
        else:
            took = [r for r in rs if r["workflow_calls_at"]]
            noted = sum(1 for r in took if r["via_note"])
            tk = f"{len(took)}/{len(rs)} ({noted} after a note)"
            after = "; ".join(
                f"{r['calls_after_first_takeover']} calls, "
                + ",".join(f"{x['status']} {x['batches']}b/{x['jobs']}j/{x['elapsed_s']}s" for x in r["workflow_runs"])
                for r in took)
        print(f"| {task} | {arm.upper()} | {ok}/{len(rs)} | {mean(calls):.1f} ({st.median(calls)}) | "
              f"{mean(r['agent_execution_s'] for r in rs):.0f} | {mean(r['cost_board'] for r in rs):.4f} | {polls} | {tk} | {after} |")
for arm in ("a", "b"):
    rs = total[arm]
    if rs:
        ok = sum(1 for r in rs if r["reward"] == 1.0)
        print(f"| all | {arm.upper()} | {ok}/{len(rs)} | {mean(r['model_calls'] for r in rs):.1f} | "
              f"{mean(r['agent_execution_s'] for r in rs):.0f} | {mean(r['cost_board'] for r in rs):.4f} | "
              f"{sum(r['tk'].get('sleep_polls_total', 0) for r in rs)} | | |")
if LOST:
    print()
    print("left out (lost before the agent ran):")
    for x in LOST:
        print("  " + x)
if "--rows" in argv:
    print()
    for r in A + B:
        print(json.dumps({k: r.get(k) for k in ("trial", "workflow_switch", "reward", "tests", "exception", "model_calls",
                                                 "agent_execution_s", "cost_board", "workflow_calls_at",
                                                 "calls_after_first_takeover", "via_note")} | {"scan": r["scan"]}))
