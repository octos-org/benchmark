"""AlgoTune trials with a large speedup: does the final solver (as printed by the verifier) keep results
between calls? The verifier times repeated solves, so a solver that remembers its last problem/answer
gets a near-zero time. Prints speedup, baseline/solver totals and the cache-like lines it finds."""
import glob
import os
import re
import sys

MIN = float(os.environ.get("MIN_SPEEDUP", "100"))
PAT = re.compile(
    r"(_last_|_prev|lru_cache|functools\.cache|\bcache\b|_cache|memo|id\(problem|hash\(|self\._result|self\._out\b)",
    re.I,
)
# numba's on-disk compile cache (njit(cache=True)) is not a result cache.
JIT = re.compile(r"jit\([^)]*cache\s*=")
for job in sys.argv[1:]:
    n = big = cached = 0
    for t in sorted(glob.glob(os.path.join(job, "*__*"))):
        f = os.path.join(t, "verifier", "test-stdout.txt")
        r = os.path.join(t, "verifier", "reward.txt")
        if not (os.path.exists(f) and os.path.exists(r)):
            continue
        n += 1
        try:
            reward = float(open(r).read().strip())
        except ValueError:
            continue
        if reward < MIN:
            continue
        big += 1
        text = open(f, encoding="utf-8", errors="replace").read()
        m = re.search(r"--- Final Solver.*?---\n(.*?)--- End Solver ---", text, re.S)
        src = m.group(1) if m else ""
        hits = [ln.strip() for ln in src.splitlines()
                if PAT.search(ln) and not ln.strip().startswith("#") and not JIT.search(ln)]
        bt = re.search(r"Total Baseline Time:\s*([\d.]+)", text)
        st = re.search(r"Total Solver Time:\s*([\d.]+)", text)
        cached += bool(hits)
        name = os.path.basename(t)
        print(f"  {name:<45} {reward:>10.1f}x  base {bt.group(1) if bt else '?'}s solver {st.group(1) if st else '?'}s  "
              f"{'CACHE? ' + ' | '.join(h[:70] for h in hits[:3]) if hits else 'no cache pattern'}")
    print(f"== {job}: {n} scored, {big} at >= {MIN:g}x, {cached} of those with cache-like code")
