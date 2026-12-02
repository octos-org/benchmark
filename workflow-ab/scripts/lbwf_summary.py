"""Summarize LB-WORKFLOW-01 jobs: one line per trial and per-arm totals. usage: lbwf_summary.py <job dir>..."""
import json, subprocess, sys, glob, statistics as st
here = __file__.rsplit("/", 1)[0]
for job in sys.argv[1:]:
    rows = []
    for t in sorted(glob.glob(job.rstrip("/") + "/*__*")):
        try:
            out = subprocess.run([sys.executable, here + "/lbwf_report2.py", t, "--json"], capture_output=True, text=True, timeout=120)
            rows.append(json.loads(out.stdout))
        except Exception as e:
            print("  (no report for", t, ":", str(e)[:80], ")")
    print(f"== {job}: {len(rows)} trials, switch={rows[0]['workflow_switch'] if rows else None}, bin={rows[0]['bin_sha'] if rows else None}")
    for r in rows:
        runs = r["workflow_runs"]
        tk = (f"takeover at call {r['workflow_calls_at'][0]} (+{r['calls_after_first_takeover']} calls after), "
              f"{len(runs)} run(s): " + "; ".join(f"{x['status']} {x['batches']}b/{x['jobs']}j/{x['elapsed_s']}s par{x['max_parallel']}" for x in runs)) if r["workflow_calls_at"] else "no takeover"
        print(f"  {r['trial']}: reward={r['reward']} tests={r.get('tests')} exc={r['exception']} calls={r['model_calls']} agent={r['agent_execution_s']}s "
              f"cost=${r['cost_board']:.4f} | {tk}")
    if rows:
        ok = [r for r in rows if r["reward"] == 1.0]
        print(f"  pass {len(ok)}/{len(rows)}; calls mean {st.mean(r['model_calls'] for r in rows):.1f} (median {st.median(r['model_calls'] for r in rows)}); "
              f"agent time mean {st.mean(r['agent_execution_s'] or 0 for r in rows):.0f}s; cost mean ${st.mean(r['cost_board'] for r in rows):.4f}; "
              f"takeovers {sum(1 for r in rows if r['workflow_calls_at'])}/{len(rows)}")
