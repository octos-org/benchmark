"""AlgoTune per-arm scores, raw and with answer-caching trials counted as 1.0 (a fail).
Uses capture/cc_compare.py's loader and statistics, so the kept/lost trials match its report.
Run from ~/hlb-local: python3 -I - <round> < algo_adjusted.py   (round = online | offline)."""
import math
import os
import sys
import types

# cc_compare.py calls main() at module level; load its functions without that last call.
_src = open(os.path.join(os.getcwd(), "capture", "cc_compare.py"), encoding="utf-8").read()
_src = _src.rstrip()
assert _src.endswith("main()")
cc = types.ModuleType("cc_compare")
exec(compile(_src[: -len("main()")], "cc_compare.py", "exec"), cc.__dict__)

# Trials whose final solver returns a remembered answer for a repeated problem (checked by eye).
CACHED = {
    "algotune-sparse-eigenvectors-com__fRXUEgx",
    "algotune-btsp__pr9hpRK",
    "algotune-sparse-eigenvectors-com__FxLAD3f",
    "algotune-count-riemann-zeta-zero__kjhdg7N",
    "algotune-polynomial-real__9gevDM3",
    "algotune-rocket-landing-optimiza__6KqYmtf",
    "algotune-sparse-eigenvectors-com__URVTwaB",
    "algotune-count-riemann-zeta-zero__5gotknT",
    "algotune-matrix-exponential__x9mZfzm",
    "algotune-sparse-eigenvectors-com__eFtfhLK",
    "algotune-fft-convolution__DaGKat8",
    "algotune-matrix-exponential__EM9T2EC",
    "algotune-sparse-eigenvectors-com__n6RGjnT",
}
ROUNDS = {
    "online": [("octos-A", "jobs/lbwf-algo20-a-20261129-2101"), ("octos-B", "jobs/lbwf-algo20-b-20261129-2101"),
               ("cc", "jobs/cc-algo20-20261130-0459")],
    "offline": [("octos-A", "jobs/off-algo20-a-20261130-1439"), ("octos-B", "jobs/off-algo20-b-20261130-1439"),
                ("cc", "jobs/off-algo20-cc-20261130-1439")],
}
res = {}
for name, job in ROUNDS[sys.argv[1]]:
    kept, lost = cc.collect([job], "algotune")
    adj = [dict(r, value=1.0) if r["trial"] in CACHED else r for r in kept]
    flagged = sum(r["trial"] in CACHED for r in kept)
    res[name] = (kept, adj)
    print(f"{name:8} trials {len(kept):2}  cached {flagged}  raw {cc.score(kept, 'algotune'):.3f}  "
          f"adjusted {cc.score(adj, 'algotune'):.3f}")
base_raw, base_adj = (cc.per_task(x, "algotune") for x in res["octos-A"])
for name in ("octos-B", "cc"):
    for label, base, rows in (("raw", base_raw, res[name][0]), ("adjusted", base_adj, res[name][1])):
        p = cc.paired(base, cc.per_task(rows, "algotune"), "algotune")
        print(f"  {name} / octos-A {label:8}: {p['tasks']} tasks, ahead {p['ahead']}, behind {p['behind']}, "
              f"ratio {p['effect']:.2f} (95% {p['lo']:.2f}-{p['hi']:.2f})")
