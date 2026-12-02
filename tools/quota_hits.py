"""Find the trials whose model provider refused calls for lack of balance (HTTP 402 Insufficient Balance).

usage: quota_hits.py <job dir>...
For each trial: its start time, model calls, and the time of its first 402 (from agent/octos.stderr.log), or "-" when
the provider never refused it. Ends with the earliest 402 seen and how many trials were hit, per job.
"""
import glob
import json
import os
import re
import sys

STAMP = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)")
earliest = None
for job in sys.argv[1:]:
    hit = clean = 0
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        try:
            with open(os.path.join(t, "result.json")) as f:
                res = json.load(f)
        except (OSError, ValueError):
            continue
        meta = ((res.get("agent_result") or {}).get("metadata") or {})
        first = None
        try:
            with open(os.path.join(t, "agent", "octos.stderr.log"), errors="replace") as f:
                for line in f:
                    if "Insufficient Balance" in line or "HTTP 402" in line:
                        m = STAMP.match(line)
                        first = m.group(1) if m else "?"
                        break
        except OSError:
            pass
        if first is None and "Insufficient Balance" in str(meta.get("octos_error") or ""):
            first = "?"
        if first:
            hit += 1
            if first != "?" and (earliest is None or first < earliest):
                earliest = first
        else:
            clean += 1
        print(f"{os.path.basename(job)} {os.path.basename(t)} start {str(res.get('started_at'))[:19]} "
              f"calls {meta.get('llm_calls')} 402 {first or '-'}")
    print(f"## {os.path.basename(job)}: hit {hit}, clean {clean}")
print(f"## earliest 402: {earliest}")
