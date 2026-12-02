"""LB-WORKFLOW-01 trial report: official result, model calls, time, cost, and workflow takeover events.

usage: lbwf_report2.py <trial dir> [--json]
A "takeover" is a `workflow_script` call with action run. Calls before the first one are what the model
spent before handing the loop over; calls after it are everything it still spent afterwards.
"""
import json, sys, glob, re
from datetime import datetime
from pathlib import Path
T = Path(sys.argv[1]); as_json = "--json" in sys.argv
BOARD = (0.20, 0.006, 0.60); LIST = (0.15, 0.015, 0.60)   # USD per M: uncached in, cached in, out
def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00")[:26] + "+00:00") if s else None
def tsl(line): return datetime.fromisoformat(line[:26] + "+00:00")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
r = json.loads((T / "result.json").read_text())
out = {"trial": r.get("trial_name"), "task": r.get("task_name")}
for k in ("agent_setup", "agent_execution", "verifier"):
    v = r.get(k) or {}; a, b = ts(v.get("started_at")), ts(v.get("finished_at"))
    out[k + "_s"] = round((b - a).total_seconds(), 1) if a and b else None
a, b = ts(r.get("started_at")), ts(r.get("finished_at"))
out["trial_s"] = round((b - a).total_seconds(), 1) if a and b else None
vr = r.get("verifier_result") or {}
out["reward"] = (vr.get("rewards") or {}).get("reward", vr.get("reward"))
out["exception"] = (r.get("exception_info") or {}).get("exception_type")
ctrf = T / "verifier/ctrf.json"
if ctrf.exists():
    s = json.loads(ctrf.read_text())["results"]["summary"]; out["tests"] = f'{s.get("passed")}/{s.get("tests")}'
meta = ((r.get("agent_result") or {}).get("metadata") or {})
out["bin_sha"] = meta.get("octos_bin_sha"); out["workflow_switch"] = meta.get("workflow_scripts"); out["octos_exit"] = meta.get("octos_exit")
log = [ANSI.sub("", l) for l in (T / "agent/octos.stderr.log").read_text(errors="replace").splitlines()]
calls, llm_s, tool_s, t_call, t_tool, runs = [], 0.0, 0.0, None, None, []
for line in log:
    if "calling LLM iteration=" in line: t_call = tsl(line)
    elif "LLM response received" in line:
        g = lambda k: int((re.search(rf"\b{k}=(\d+)", line) or [0, 0])[1])
        calls.append(dict(inp=g("input_tokens"), out=g("output_tokens"), cr=g("cache_read_tokens"), names=(re.search(r"tool_names=(\S*)", line) or [0, ""])[1]))
        if t_call: llm_s += (tsl(line) - t_call).total_seconds(); t_call = None
    elif "executing tool batch" in line: t_tool = tsl(line)
    elif "all tools in batch completed" in line and t_tool: tool_s += (tsl(line) - t_tool).total_seconds(); t_tool = None
    elif "workflow script run ended" in line:
        f = dict(re.findall(r'(\w+)=("[^"]*"|\S+)', line.split("workflow script run ended", 1)[1]))
        runs.append({"after_call": len(calls), "run_id": f.get("run_id", "").strip('"'), "status": f.get("status"), "resumed": f.get("resumed"),
                     "batches": int(f.get("batches", 0)), "jobs": int(f.get("jobs", 0)), "replayed": int(f.get("replayed", 0)), "not_ok": int(f.get("not_ok", 0)),
                     "max_parallel": int(f.get("max_parallel", 0)), "job_s": round(int(f.get("job_ms", 0)) / 1000, 1), "elapsed_s": round(int(f.get("elapsed_ms", 0)) / 1000, 1)})
miss, hit, n_out = sum(c["inp"] for c in calls), sum(c["cr"] for c in calls), sum(c["out"] for c in calls)
cost = lambda p: round((miss * p[0] + hit * p[1] + n_out * p[2]) / 1e6, 5)
out.update(model_calls=len(calls), model_s=round(llm_s), tools_s=round(tool_s), input_tokens=miss + hit, cached_tokens=hit, output_tokens=n_out,
           cost_board=cost(BOARD), cost_list=cost(LIST))
wf = [i + 1 for i, c in enumerate(calls) if "workflow_script" in c["names"]]
out["workflow_calls_at"] = wf            # 1-based index of the model call that issued each workflow_script call
out["calls_before_first_takeover"] = (wf[0] - 1) if wf else None
out["calls_after_first_takeover"] = (len(calls) - wf[0]) if wf else None
out["workflow_runs"] = runs
out["workflow_run_s"] = round(sum(x["elapsed_s"] for x in runs), 1)
out["workflow_jobs"] = sum(x["jobs"] - x["replayed"] for x in runs)
names = {}
for c in calls:
    for n in filter(None, c["names"].split(",")): names[n] = names.get(n, 0) + 1
out["tool_calls"] = names
out["paths"] = {"trial": str(T), "stderr": str(T / "agent/octos.stderr.log"),
                "session": (glob.glob(str(T / "agent/octos-home/users/*/sessions/default.jsonl")) or [None])[0],
                "ledger": (glob.glob(str(T / "agent/octos-home/context_ledgers/*.transitions.jsonl")) or [None])[0]}
if as_json: print(json.dumps(out))
else:
    for k, v in out.items():
        if k == "workflow_runs":
            print("workflow_runs:"); [print("   ", x) for x in v]
        else: print(f"{k}: {v}")
