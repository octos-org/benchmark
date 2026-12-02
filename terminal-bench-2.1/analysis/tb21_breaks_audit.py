"""List trials with prompt-cache breaks or append-only audit lines, with the call number of each break and the first
audit lines. Run on EC2 from ~/hlb-local: .venv/bin/python -I tb21_breaks_audit.py JOB [ONLY_TASK,...]"""
import glob, re, sys
from pathlib import Path
ANSI = re.compile(r"\x1b\[[0-9;]*m")
END = re.compile(r"LLM response received iteration=(\d+).*?input_tokens=(\d+) output_tokens=(\d+) cache_read_tokens=(\d+)")
job = sys.argv[1]
only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
for log in sorted(glob.glob(f"jobs/{job}/*/agent/octos.stderr.log")):
    trial = Path(log).parent.parent.name
    if only and trial.rsplit("__", 1)[0] not in only:
        continue
    prev, brks, audits, n = None, [], [], 0
    for raw in open(log, errors="replace"):
        line = ANSI.sub("", raw)
        if "append-only audit:" in line:
            audits.append(line.strip()[:260])
        m = END.search(line)
        if not m:
            continue
        n += 1
        fresh, cached = int(m[2]), int(m[4])
        if prev is not None and prev - cached > 256:
            brks.append(f"call {m[1]}: cached {cached} < prev {prev} (refill {prev - cached})")
        prev = fresh + cached
    if brks or audits:
        print(f"== {trial}: {n} calls, {len(brks)} breaks, {len(audits)} audit lines")
        for b in brks[:6]:
            print("   break", b)
        for a in audits[:3]:
            print("   audit", a)
