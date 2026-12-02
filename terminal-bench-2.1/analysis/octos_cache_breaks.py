"""Where does Octos's prompt cache break mid-run? Reads every build C trial's agent/octos.stderr.log on the EC2 host.
Each "LLM response received" line gives a call's fresh input (input_tokens), cached input (cache_read_tokens) and output.
In an append-only conversation, call i's cached part should cover call i-1's whole prompt (fresh + cached), give or
take the provider's cache block size. A call whose cached part falls short of that by more than SLACK tokens is a
break: the shortfall is prompt that was cached before and had to be prefilled again.
Also counts the fixed dispatcher's discover_tools / run_tool calls and the prompt-manager's rewrite events.
Run on the EC2 host: python3 -I - < octos_cache_breaks.py"""
import collections
import glob
import os
import re

JOBS = ["octos-tb21-low-ck3-20261123-0920"] + [f"octos-tb21-low-ck3fix{i}-20261123-1223" for i in (1, 2, 3)]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
CALL = re.compile(r"LLM response received .*?tool_names=(?P<tools>.*?) tool_ids=.*?input_tokens=(?P<fresh>\d+) "
                  r"output_tokens=(?P<out>\d+) cache_read_tokens=(?P<cached>\d+).*?session=(?P<sess>\S+)")
CALL_NOTOOLS = re.compile(r"LLM response received .*?input_tokens=(?P<fresh>\d+) output_tokens=(?P<out>\d+) "
                          r"cache_read_tokens=(?P<cached>\d+).*?session=(?P<sess>\S+)")
PREP = re.compile(r"prepared model prompt .*?compaction_performed=(?P<comp>\w+) messages_before=(?P<b>\d+) "
                  r"messages_after=(?P<a>\d+)")
SLACK = 256

tot = collections.Counter()
first_prompt = []
per_trial = []
tool_calls = collections.Counter()
for job in JOBS:
    for log in sorted(glob.glob(os.path.join(os.path.expanduser("~/hlb-local/jobs"), job, "*__*", "agent", "octos.stderr.log"))):
        trial = log.split("/")[-3]
        last = {}
        t = collections.Counter()
        with open(log, encoding="utf-8", errors="replace") as f:
            for raw in f:
                line = ANSI.sub("", raw)
                if "prepared model prompt" in line:
                    m = PREP.search(line)
                    if m:
                        t["prep"] += 1
                        t["compactions"] += m["comp"] == "true"
                        t["msg_drops"] += int(m["a"]) < int(m["b"])
                    continue
                if "LLM response received" not in line:
                    continue
                m = CALL.search(line) or CALL_NOTOOLS.search(line)
                if not m:
                    continue
                fresh, cached, out = int(m["fresh"]), int(m["cached"]), int(m["out"])
                tools = [x.strip() for x in (m.groupdict().get("tools") or "").split(",") if x.strip()]
                for x in tools:
                    tool_calls[x] += 1
                t["calls"] += 1
                t["dispatch_calls"] += any(x in ("discover_tools", "run_tool") for x in tools)
                t["fresh"] += fresh; t["cached"] += cached; t["out"] += out
                prev = last.get(m["sess"])
                if prev is None:
                    if not last:
                        first_prompt.append(fresh + cached)
                else:
                    short = prev - cached
                    if short > SLACK:
                        t["breaks"] += 1; t["refill"] += short
                last[m["sess"]] = fresh + cached
                t["sessions"] = len(last)
        if t["calls"]:
            per_trial.append((trial, t))
            tot.update(t)

n = len(per_trial)
print(f"trials {n}, calls {tot['calls']}, fresh {tot['fresh'] / 1e6:.2f}M, cached {tot['cached'] / 1e6:.1f}M, "
      f"hit {100 * tot['cached'] / (tot['fresh'] + tot['cached']):.1f}%")
first_prompt.sort()
print(f"first call's prompt (fixed prefix + task): median {first_prompt[len(first_prompt) // 2] / 1e3:.1f}k, "
      f"min {first_prompt[0] / 1e3:.1f}k")
print(f"cache breaks (cached part short of the previous prompt by > {SLACK}): {tot['breaks']} in "
      f"{sum(1 for _, t in per_trial if t['breaks'])} trials; re-prefilled {tot['refill'] / 1e3:.0f}k tokens = "
      f"{100 * tot['refill'] / tot['fresh']:.1f}% of all fresh input")
print(f"prompt-manager events: {tot['prep']} prepares, {tot['compactions']} compactions, "
      f"{tot['msg_drops']} with fewer messages after; trials with >1 session: {sum(1 for _, t in per_trial if t['sessions'] > 1)}")
print(f"calls using discover_tools/run_tool: {tot['dispatch_calls']} of {tot['calls']} "
      f"({100 * tot['dispatch_calls'] / tot['calls']:.1f}%); in {sum(1 for _, t in per_trial if t['dispatch_calls'])} trials")
print("tool use:", ", ".join(f"{k} {v}" for k, v in tool_calls.most_common(14)))
print("trials with the most re-prefilled tokens:")
for trial, t in sorted(per_trial, key=lambda x: -x[1]["refill"])[:8]:
    print(f"  {trial:48} breaks {t['breaks']:3}  re-prefilled {t['refill'] / 1e3:6.1f}k  calls {t['calls']:4}  "
          f"fresh {t['fresh'] / 1e3:6.1f}k")
