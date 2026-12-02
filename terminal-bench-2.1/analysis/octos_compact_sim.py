"""Two checks on Octos build C (TB2.1) per-call usage, from agent/octos.stderr.log on the EC2 host.
1. Does every prompt-cache break follow a read_file batch with a small text result (an image attachment)?
2. What would compaction save at the board's prices ($0.20 fresh, $0.006 cached, $0.60 output per M)?
   Replays each trial's real prompt sizes: when the simulated prompt passes T, a summary call (reads the prompt from
   cache, writes 3k) shrinks it to R, the next call prefills R minus the 8.1k cached prefix, and every later call reads
   that much less from cache. The run's own steps are assumed unchanged, so this is the token arithmetic only.
Run on the EC2 host: python3 -I - < octos_compact_sim.py"""
import collections
import glob
import os
import re

JOBS = ["octos-tb21-low-ck3-20261123-0920"] + [f"octos-tb21-low-ck3fix{i}-20261123-1223" for i in (1, 2, 3)]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
CALL = re.compile(r"LLM response received .*?input_tokens=(\d+) output_tokens=(\d+) cache_read_tokens=(\d+)")
BATCH = re.compile(r"executing tool batch .*?tool_names=(\S+)")
DONE = re.compile(r"all tools in batch completed .*?total_result_bytes=(\d+)")
FRESH, CACHED, OUT = 0.20e-6, 0.006e-6, 0.60e-6
PREFIX, SUMMARY = 8100, 3000

trials = []
why = collections.Counter()
break_tasks = collections.Counter()
for job in JOBS:
    for log in glob.glob(os.path.join(os.path.expanduser("~/hlb-local/jobs"), job, "*__*", "agent", "octos.stderr.log")):
        calls, prev, batch, size = [], None, None, None
        for raw in open(log, encoding="utf-8", errors="replace"):
            line = ANSI.sub("", raw)
            m = BATCH.search(line)
            if m:
                batch = m[1]
                continue
            m = DONE.search(line)
            if m:
                size = int(m[1])
                continue
            m = CALL.search(line)
            if not m:
                continue
            fresh, out, cached = int(m[1]), int(m[2]), int(m[3])
            if prev is not None and prev - cached > 256:
                image = batch is not None and "read_file" in batch and size is not None and size < 1000
                why["after an image read" if image else f"after {batch} ({size} bytes)"] += 1
                break_tasks[log.split("/")[-3].split("__")[0]] += 1
            prev = fresh + cached
            calls.append((fresh, cached, out))
            batch = size = None
        if calls:
            trials.append(calls)

print("cache breaks by what came just before:", dict(why))
print("tasks with breaks:", ", ".join(f"{k} {v}" for k, v in break_tasks.most_common()))

n = len(trials)
base = sum(f * FRESH + c * CACHED + o * OUT for t in trials for f, c, o in t) / n
print(f"\n{n} trials, baseline ${base:.4f} per trial at board prices")
for T, R in ((64000, 20000), (100000, 25000), (150000, 30000)):
    cost = comps = touched = 0
    for t in trials:
        offset = 0; k = 0
        for f, c, o in t:
            p = f + c - offset
            if p > T:
                cost += p * CACHED + SUMMARY * OUT       # summary call
                offset += p - R; k += 1
                cost += (R - PREFIX) * FRESH + PREFIX * CACHED + o * OUT   # refill on the next real call
            else:
                cost += f * FRESH + max(c - offset, 0) * CACHED + o * OUT
        comps += k; touched += k > 0
    print(f"compact at {T // 1000}k to {R // 1000}k: {comps} compactions in {touched} trials; "
          f"${cost / n:.4f} per trial, saves ${base - cost / n:.4f} ({100 * (base - cost / n) / base:.1f}%)")
