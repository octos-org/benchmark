"""For each named TB2.1 task: board pass votes per harness (DeepSeek-V4.1-Flash, low) and every local job's outcomes
(P pass, F fail, - unscored). Run on EC2 from ~/hlb-local: .venv/bin/python -I tb21_task_history.py TASK..."""
import collections, json, os, sys
from pathlib import Path
os.chdir(Path.home() / "hlb-local"); sys.path.insert(0, str(Path.home() / "hlb-local"))
import analyze
board, _ = analyze.load_board("low")
for task in sys.argv[1:]:
    votes = {h: board[h].get(task) for h in sorted(board)}
    allv = [x for v in votes.values() if v for x in v]
    print(f"{task:22} board {sum(allv)}/{len(allv)}  " + " ".join(f"{h}:{sum(v)}/{len(v)}" for h, v in votes.items() if v))
    hist = collections.defaultdict(list)
    for rf in sorted(Path("jobs").glob(f"*/{task}__*/result.json")):
        r = json.loads(rf.read_text())
        rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        hist[rf.parent.parent.name].append("P" if rew is not None and float(rew) >= 1 else ("-" if rew is None else "F"))
    for j, v in hist.items():
        print(f"    {j:44} {''.join(v)}")
