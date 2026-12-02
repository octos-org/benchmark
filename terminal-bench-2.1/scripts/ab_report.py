"""TB2.1 A/B report for plan steps 2 and 3, second attempt (2026-12-01). Run on the EC2 host from ~/hlb-local:
    .venv/bin/python -I - BASE_JOBS ARM_JOBS [ARM_JOBS ...] < tb21_ab_report2.py
Each argument is one job or several joined by commas (pooled). Every scored attempt counts (no 3-attempt cap),
because the step 2 arm ran 6 attempts per task and the pooled baseline 6-12.
Per arm, on the tasks it shares with the base:
  - pass rate (mean of per-task rates), calls per trial (mean and median), $/trial at board prices, cache hit
    rate, cache breaks and re-prefilled tokens per trial, model minutes, timeouts, append-only audit warnings;
  - a task-level bootstrap 95% interval for the arm-minus-base difference in pass rate and in calls;
  - image reads and repeat reads per trial (read_file of an image path already read in that trial);
  - for trials that reached 25 calls, the calls made after call 25 (step 3's first progress note).
Then a per-task table."""
import collections
import datetime
import glob
import json
import os
import random
import re
import statistics
import sys
from pathlib import Path

os.chdir(Path.home() / "hlb-local")
sys.path.insert(0, str(Path.home() / "hlb-local"))
import analyze  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*m")
TS = re.compile(r"^(\S+Z)")
START = re.compile(r"calling LLM iteration=(\d+)")
END = re.compile(r"LLM response received iteration=(\d+).*?input_tokens=(\d+) output_tokens=(\d+) cache_read_tokens=(\d+)")
IMG = re.compile(r"\.(png|jpe?g|gif|webp|bmp)$", re.I)


def when(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def log_profile(job, trial):
    log = Path("jobs") / job / trial / "agent" / "octos.stderr.log"
    out = {"breaks": 0, "refill": 0, "fresh": 0, "cached": 0, "model_s": 0.0, "audit": 0}
    if not log.is_file():
        return out
    prev, started = None, {}
    for raw in open(log, encoding="utf-8", errors="replace"):
        line = ANSI.sub("", raw)
        if "append-only audit:" in line:
            out["audit"] += 1
        t = TS.match(line)
        m = START.search(line)
        if m and t:
            started[m[1]] = when(t[1])
            continue
        m = END.search(line)
        if not m:
            continue
        fresh, cached = int(m[2]), int(m[4])
        if t and m[1] in started:
            sec = (when(t[1]) - started.pop(m[1])).total_seconds()
            if 0 < sec < 900:
                out["model_s"] += sec
        if prev is not None and prev - cached > 256:
            out["breaks"] += 1
            out["refill"] += prev - cached
        out["fresh"] += fresh
        out["cached"] += cached
        prev = fresh + cached
    return out


def image_reads(job, trial):
    """(image paths read, repeat reads) from the trial's context ledger tool calls."""
    reads, repeats, seen, calls = 0, 0, set(), set()
    for f in sorted(glob.glob(f"jobs/{job}/{trial}/agent/octos-home/context_ledgers/*.transitions.jsonl")):
        for line in open(f, encoding="utf-8", errors="replace"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for it in (rec.get("transition") or {}).get("items") or []:
                k = it.get("kind")
                if not isinstance(k, dict) or k.get("type") != "assistant_tool_call" or k.get("call_id") in calls:
                    continue
                calls.add(k.get("call_id"))
                name, args = k.get("name"), k.get("arguments") or {}
                if name == "run_tool":
                    name, args = args.get("name"), args.get("arguments") or {}
                if name != "read_file" or not isinstance(args, dict):
                    continue
                paths = [args.get("path")] if args.get("path") else []
                for x in args.get("files") or []:
                    paths.append(x.get("path") if isinstance(x, dict) else x)
                for p in paths:
                    if isinstance(p, str) and IMG.search(p):
                        reads += 1
                        repeats += p in seen
                        seen.add(p)
    return reads, repeats


def load(spec):
    rows = []
    for job in spec.split(","):
        for t in analyze.load_trials([Path("jobs") / job], None):
            if t["verdict"] not in ("pass", "fail"):
                continue
            t.update(log_profile(job, t["trial"]))
            t["img_reads"], t["img_repeats"] = image_reads(job, t["trial"])
            rows.append(t)
    return rows


def by_task(rows, tasks):
    out = collections.defaultdict(list)
    for t in rows:
        if t["task"] in tasks:
            out[t["task"]].append(t)
    return out


def summary(rows, tasks):
    g = by_task(rows, tasks)
    rows = [t for v in g.values() for t in v]
    n = len(rows) or 1
    fresh = sum(t["fresh"] for t in rows)
    cached = sum(t["cached"] for t in rows)
    calls = [t.get("llm_calls") or 0 for t in rows]
    late = [c - 25 for c in calls if c >= 25]
    return {
        "trials": len(rows),
        "pass": statistics.mean(sum(x["verdict"] == "pass" for x in v) / len(v) for v in g.values()) if g else float("nan"),
        "calls": sum(calls) / n,
        "median": statistics.median(calls) if calls else float("nan"),
        "cost": sum(t.get("cost_board") or 0 for t in rows) / n,
        "hit": cached / (fresh + cached) if fresh + cached else float("nan"),
        "breaks": sum(t["breaks"] for t in rows) / n,
        "refill_k": sum(t["refill"] for t in rows) / n / 1e3,
        "model_min": sum(t["model_s"] for t in rows) / n / 60,
        "timeouts": sum(1 for t in rows if t.get("timeout")),
        "audit": sum(t["audit"] for t in rows),
        "img": sum(t["img_reads"] for t in rows) / n,
        "rep": sum(t["img_repeats"] for t in rows) / n,
        "late_n": len(late),
        "late": statistics.mean(late) if late else float("nan"),
        "over50": sum(c > 50 for c in calls),
    }


def boot_diff(base, arm, tasks, key, n=4000, seed=7):
    """Arm minus base, task-level bootstrap: resample tasks, then trials within each task."""
    gb, ga = by_task(base, tasks), by_task(arm, tasks)
    ts = sorted(set(gb) & set(ga))
    val = (lambda x: x["verdict"] == "pass") if key == "pass" else (lambda x: x.get("llm_calls") or 0)
    rnd, diffs = random.Random(seed), []
    for _ in range(n):
        pick = [rnd.choice(ts) for _ in ts]
        d = []
        for t in pick:
            b = [val(rnd.choice(gb[t])) for _ in gb[t]]
            a = [val(rnd.choice(ga[t])) for _ in ga[t]]
            d.append(statistics.mean(a) - statistics.mean(b))
        diffs.append(statistics.mean(d))
    diffs.sort()
    point = statistics.mean(statistics.mean(map(val, ga[t])) - statistics.mean(map(val, gb[t])) for t in ts)
    return point, diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


base_spec, arm_specs = sys.argv[1], sys.argv[2:]
base = load(base_spec)
print(f"base = {base_spec}")
for arm_spec in arm_specs:
    arm = load(arm_spec)
    tasks = {t["task"] for t in arm} & {t["task"] for t in base}
    tasks -= set(filter(None, os.environ.get("EXCLUDE", "").split(",")))  # e.g. tasks another fix targets
    if os.environ.get("ONLY"):  # restrict to a named task set, e.g. the image tasks
        tasks &= set(filter(None, os.environ["ONLY"].split(",")))
    print(f"\n=== {arm_spec}: {len(tasks)} shared tasks")
    print(f"{'':5} {'trials':>6} {'pass':>5} {'calls':>6} {'median':>6} {'$/trial':>8} {'hit':>6} {'breaks':>6} "
          f"{'refill k':>8} {'model min':>9} {'tmo':>4} {'audit':>5} {'img':>5} {'rereads':>7} {'>50':>4} "
          f"{'n>=25':>5} {'after 25':>8}")
    for name, rows in (("base", base), ("arm", arm)):
        s = summary(rows, tasks)
        print(f"{name:5} {s['trials']:6} {s['pass']:5.2f} {s['calls']:6.1f} {s['median']:6.1f} {s['cost']:8.4f} "
              f"{s['hit']:6.3f} {s['breaks']:6.1f} {s['refill_k']:8.1f} {s['model_min']:9.1f} {s['timeouts']:4} "
              f"{s['audit']:5} {s['img']:5.1f} {s['rep']:7.1f} {s['over50']:4} {s['late_n']:5} {s['late']:8.1f}")
    for key in ("pass", "calls"):
        p, lo, hi = boot_diff(base, arm, tasks, key)
        print(f"  arm - base, {key:5}: {p:+.3f}  (95% {lo:+.3f} to {hi:+.3f}, task-level bootstrap)")
    print(f"\n{'task':34} {'calls b':>7} {'calls a':>7} {'pass b':>7} {'pass a':>7} {'brk b':>6} {'brk a':>6} "
          f"{'img b':>6} {'img a':>6} {'rep b':>6} {'rep a':>6}")
    gb, ga = by_task(base, tasks), by_task(arm, tasks)
    for task in sorted(tasks):
        b, a = gb[task], ga[task]
        mean = lambda v, k: sum(x.get(k) or 0 for x in v) / max(len(v), 1)  # noqa: E731
        pb = f"{sum(x['verdict'] == 'pass' for x in b)}/{len(b)}"
        pa = f"{sum(x['verdict'] == 'pass' for x in a)}/{len(a)}"
        print(f"{task:34} {mean(b, 'llm_calls'):7.1f} {mean(a, 'llm_calls'):7.1f} {pb:>7} {pa:>7} "
              f"{mean(b, 'breaks'):6.1f} {mean(a, 'breaks'):6.1f} {mean(b, 'img_reads'):6.1f} {mean(a, 'img_reads'):6.1f} "
              f"{mean(b, 'img_repeats'):6.1f} {mean(a, 'img_repeats'):6.1f}")
