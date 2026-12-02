"""Print each workflow_script call of a trial and what it returned, from the trial's context ledger.

usage: lbwf_wf_calls.py <trial dir> [max chars per field, default 2500]
A call is a ledger item whose kind has name "workflow_script"; its result is the first later item with an envelope
(the tool output the model saw, envelope.model_visible_content).
"""
import glob
import json
import os
import sys

trial = sys.argv[1]
cap = int(sys.argv[2]) if len(sys.argv) > 2 else 2500
items = []
for f in sorted(glob.glob(os.path.join(trial, "agent", "octos-home", "context_ledgers", "*.transitions.jsonl"))):
    with open(f) as fh:
        for line in fh:
            rec = json.loads(line)
            for it in (rec.get("transition") or {}).get("items") or []:
                if isinstance(it.get("kind"), dict):
                    items.append(it["kind"])

for i, k in enumerate(items):
    if k.get("name") != "workflow_script":
        continue
    print(f"=== workflow_script call (item {i})")
    for key, val in (k.get("arguments") or {}).items():
        s = val if isinstance(val, str) else json.dumps(val)
        print(f"[{key}]\n{s[:cap]}")
    for j in range(i + 1, len(items)):
        env = items[j].get("envelope")
        if env:
            print(f"--- result (item {j}):\n{(env.get('model_visible_content') or '')[:cap]}\n")
            break
