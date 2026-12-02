"""Rebuild the "25 medium TB2.1 tasks" set from octos-tb21-long-run-findings: tasks whose pooled pass rate over
Octos build C (first 3 scored attempts), pi and opencode (board, DeepSeek-V4.1-Flash, low effort) is 30-80%.
Prints the set, its size, and Octos build C's mean calls per trial on it (the note says 50.5; pi 30.6, opencode 30.9).
Run on the EC2 host from ~/hlb-local: .venv/bin/python -I - < tb21_medium_tasks.py"""
import os
import sys
from pathlib import Path

os.chdir(Path.home() / "hlb-local")
sys.path.insert(0, str(Path.home() / "hlb-local"))
import analyze  # noqa: E402  (the repo's own loader: same verdict rules as every report)

JOBS = [Path("jobs/octos-tb21-low-ck3-20261123-0920")] + [Path(f"jobs/octos-tb21-low-ck3fix{i}-20261123-1223")
                                                          for i in (1, 2, 3)]
trials = [t for t in analyze.load_trials(JOBS) if t["verdict"] in ("pass", "fail")]
board, _ = analyze.load_board("low")
octos = {}
for t in trials:
    octos.setdefault(t["task"], []).append(t)
rows = []
for task, ts in sorted(octos.items()):
    votes = [1 if t["verdict"] == "pass" else 0 for t in ts]
    for harness in ("pi", "opencode"):
        votes += board.get(harness, {}).get(task, [])
    rate = sum(votes) / len(votes) if votes else 0
    calls = [t.get("calls") or t.get("tool_calls") or t.get("llm_calls") for t in ts]
    rows.append((task, rate, len(votes), calls))
medium = [r for r in rows if 0.3 <= r[1] <= 0.8]
print(f"{len(rows)} tasks scored; medium (pooled 30-80%): {len(medium)}")
print(" ".join(r[0] for r in medium))
known = [c for r in medium for c in r[3] if c is not None]
if known:
    print(f"Octos build C mean calls per trial on them: {sum(known) / len(known):.1f} over {len(known)} trials")
print("keys on a trial record:", sorted(trials[0].keys()))
print("harness names on the board:", sorted(board.keys()))
