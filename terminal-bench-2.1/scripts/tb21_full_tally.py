"""Tally verdicts, exceptions, octos errors and binary shas per job (run on EC2 from ~/hlb-local)."""
import collections, os, sys
from pathlib import Path
os.chdir(Path.home() / "hlb-local"); sys.path.insert(0, str(Path.home() / "hlb-local"))
import analyze
for job in sys.argv[1:]:
    rows = analyze.load_trials([Path("jobs") / job], None)
    print(f"== {job}: {len(rows)} trials, {len({r['task'] for r in rows})} tasks")
    print("  verdicts", dict(collections.Counter(r["verdict"] for r in rows)))
    print("  exceptions", dict(collections.Counter(r["exception"] for r in rows if r["exception"])))
    print("  octos_exit", dict(collections.Counter(r["octos_exit"] for r in rows)))
    print("  bin sha", dict(collections.Counter((r["octos_bin_sha"] or "")[:12] for r in rows)))
    errs = collections.Counter(str(r["octos_error"])[:90] for r in rows if r["octos_error"])
    for e, n in errs.most_common(12):
        print(f"  err x{n}: {e}")
    inf = [r for r in rows if r["verdict"] == "infra"]
    for r in inf:
        print(f"  infra {r['task']:34} exc={r['exception']} exit={r['octos_exit']} calls={r['llm_calls']} err={str(r['octos_error'])[:70]}")
    per = collections.Counter(r["task"] for r in rows if r["verdict"] in ("pass", "fail"))
    short = {t: n for t, n in per.items() if n < 3}
    print("  tasks with <3 scored trials:", short)
    sig = [r for r in rows if r["octos_exit"] in (137, 143, -9, -15) and not r["timeout"]]
    print(f"  signal-killed (137/143, no timeout): {len(sig)}", collections.Counter(r["task"] for r in sig).most_common(8))
    print(f"  timeouts: {sum(r['timeout'] for r in rows)}", collections.Counter(r["task"] for r in rows if r["timeout"]).most_common(10))
    zero = [r for r in rows if (r["llm_calls"] or 0) == 0]
    print(f"  zero-call trials: {len(zero)}", collections.Counter(r["task"] for r in zero).most_common(8))
