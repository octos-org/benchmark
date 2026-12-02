"""Classify a trial's model calls around the first workflow_script call. usage: lbwf_takeover.py <trial dir> [--json]

Calls after the takeover are split into: workflow_script calls (each starts or checks a whole loop), looks into
workflow run folders (runs/, jobs/, outcome.json), sleep-polls, and other work (fixing the script, applying and
verifying the answer).
"""
import json, sys, glob, re
T = sys.argv[1]
f = (glob.glob(T + "/agent/octos-home/users/*/sessions/default.jsonl") or [None])[0]
calls = []
if f:
    for line in open(f, errors="replace"):
        try: d = json.loads(line)
        except Exception: continue
        if d.get("role") != "assistant": continue
        tcs = d.get("tool_calls") or []
        if not tcs: continue
        # one model call may issue several tool calls; classify the call by its tool calls
        kinds = []
        for tc in tcs:
            a = tc.get("arguments") or {}
            if isinstance(a, str):
                try: a = json.loads(a)
                except Exception: a = {}
            name = tc.get("name")
            if name == "workflow_script":
                kinds.append("workflow:" + str(a.get("action")))
            elif name == "exec_command":
                c = a.get("cmd") or ""
                if re.search(r"\bsleep\s+\d", c): kinds.append("sleep-poll")
                elif re.search(r"/runs/|\bruns/|/jobs/|outcome\.json|output\.json|journal\.jsonl", c): kinds.append("look-at-run")
                else: kinds.append("other:exec")
            else:
                kinds.append("other:" + str(name))
        calls.append(kinds)
first = next((i for i, k in enumerate(calls) if any(x.startswith("workflow:") for x in k)), None)
out = {"trial": T.rstrip("/").rsplit("/", 1)[-1], "calls_with_tools": len(calls), "first_workflow_call": None if first is None else first + 1}
if first is not None:
    after = calls[first + 1:]
    def count(pred): return sum(1 for k in after if any(pred(x) for x in k))
    out.update(after=len(after), workflow_calls_after=count(lambda x: x.startswith("workflow:")),
               look_at_run=count(lambda x: x == "look-at-run"), sleep_polls=count(lambda x: x == "sleep-poll"),
               other=sum(1 for k in after if all(not x.startswith("workflow:") and x not in ("look-at-run", "sleep-poll") for x in k)),
               actions=[x for k in calls for x in k if x.startswith("workflow:")])
out["sleep_polls_total"] = sum(1 for k in calls if "sleep-poll" in k)
print(json.dumps(out) if "--json" in sys.argv else "\n".join(f"{k}: {v}" for k, v in out.items()))
