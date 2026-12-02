"""Model time per call vs prompt size, cache misses and output, for Octos build C on TB2.1 (EC2 host).
Latency = "calling LLM iteration=N" to "LLM response received iteration=N" in agent/octos.stderr.log.
Prints medians by prompt-size bucket and a least-squares fit:
seconds ~ a + b * output_k + c * cached_prompt_k + d * fresh_prompt_k.
Run on the EC2 host: python3 -I - < octos_call_latency.py"""
import datetime
import glob
import os
import re

JOBS = ["octos-tb21-low-ck3-20261123-0920"] + [f"octos-tb21-low-ck3fix{i}-20261123-1223" for i in (1, 2, 3)]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
TS = re.compile(r"^(\S+Z)")
START = re.compile(r"calling LLM iteration=(\d+)")
END = re.compile(r"LLM response received iteration=(\d+).*?input_tokens=(\d+) output_tokens=(\d+) cache_read_tokens=(\d+)")


def when(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


rows = []  # (seconds, output, cached, fresh, broke)
for job in JOBS:
    for log in glob.glob(os.path.join(os.path.expanduser("~/hlb-local/jobs"), job, "*__*", "agent", "octos.stderr.log")):
        started = {}
        prev_prompt = None
        for raw in open(log, encoding="utf-8", errors="replace"):
            line = ANSI.sub("", raw)
            t = TS.match(line)
            if not t:
                continue
            m = START.search(line)
            if m:
                started[m[1]] = when(t[1])
                continue
            m = END.search(line)
            if not m or m[1] not in started:
                continue
            sec = (when(t[1]) - started.pop(m[1])).total_seconds()
            fresh, out, cached = int(m[2]), int(m[3]), int(m[4])
            broke = prev_prompt is not None and prev_prompt - cached > 256
            prev_prompt = fresh + cached
            if 0 < sec < 900:
                rows.append((sec, out, cached, fresh, broke))


def med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else float("nan")


print(f"calls {len(rows)}; median {med([r[0] for r in rows]):.1f} s, median output {med([r[1] for r in rows])}")
for lo, hi in ((0, 16e3), (16e3, 32e3), (32e3, 64e3), (64e3, 128e3), (128e3, 1e9)):
    b = [r for r in rows if lo <= r[2] + r[3] < hi]
    if b:
        print(f"  prompt {lo / 1e3:4.0f}k-{hi / 1e3 if hi < 1e8 else 999:4.0f}k: {len(b):5} calls, median {med([r[0] for r in b]):5.1f} s, "
              f"median output {med([r[1] for r in b]):5}, median s per 1k output {med([r[0] / max(r[1], 1) * 1e3 for r in b]):5.1f}")
br = [r for r in rows if r[4]]
print(f"  calls right after a cache break: {len(br)}, median {med([r[0] for r in br]):.1f} s, median fresh {med([r[3] for r in br])}")


# Least squares on [1, out_k, cached_k, fresh_k] via the normal equations.
X = [(1.0, r[1] / 1e3, r[2] / 1e3, r[3] / 1e3) for r in rows]
y = [r[0] for r in rows]
k = 4
A = [[sum(x[i] * x[j] for x in X) for j in range(k)] for i in range(k)]
v = [sum(x[i] * yy for x, yy in zip(X, y)) for i in range(k)]
for c in range(k):  # Gauss-Jordan
    p = max(range(c, k), key=lambda r: abs(A[r][c]))
    A[c], A[p] = A[p], A[c]; v[c], v[p] = v[p], v[c]
    for r in range(k):
        if r != c:
            f = A[r][c] / A[c][c]
            A[r] = [a - f * b for a, b in zip(A[r], A[c])]; v[r] -= f * v[c]
coef = [v[i] / A[i][i] for i in range(k)]
print(f"fit: {coef[0]:.2f} s + {coef[1]:.2f} s per 1k output + {coef[2] * 10:.3f} s per 10k cached prompt "
      f"+ {coef[3] * 10:.3f} s per 10k fresh prompt")
