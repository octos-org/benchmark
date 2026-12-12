#!/usr/bin/env python3
"""Turn the GAAC runner's summary.json files (one per task and arm) into one CSV row per run,
adding the grading service's score when there is one.

usage: python3 -I export_runs.py OUT.csv GRADES.jsonl ARM=WORKDIR [ARM=WORKDIR ...]

WORKDIR/<task>/r1/summary.json is the runner output for that task; the last attempt is used.
GRADES.jsonl: the grading service's results, one object per submission, with "summary" (the
summary.json path, .../<arm>/<task>/r1/summary.json), "quality_score" and, if the grader refused
the upload, a "rejected" key. The last line for a run wins.
Only counted fields are copied; task text, agent output and request bodies are not read.
"""
import csv, glob, json, os, sys

COLS = ["arm", "task", "track", "attempt", "runner_class", "exit_code", "timed_out", "wall_s",
        "model_requests", "input_tokens", "cached_tokens", "output_tokens",
        "deliverables", "deliverables_required", "grader_score", "grader_note"]

grades = {}
for line in open(sys.argv[2]):
    g = json.loads(line)
    arm, task = g["summary"].split(os.sep)[-4:-2]
    grades[(arm, task)] = {"score": g.get("quality_score"), "note": "upload refused" if g.get("rejected") else ""}

with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, COLS); w.writeheader()
    for spec in sys.argv[3:]:
        arm, wd = spec.split("=", 1)
        for p in sorted(glob.glob(os.path.join(wd, "*", "r1", "summary.json"))):
            if os.path.basename(os.path.dirname(os.path.dirname(p))).startswith("ex-"):
                continue  # the runner's example task, used as a set-up check only
            r = json.load(open(p))["runs"][-1]
            a, pr = r["accounting"], r["process"]
            req = 12 if r["track"] == "finance" else 1
            missing = sum("缺交付物" in x or "missing deliverable" in x for x in r["reasons"])
            g = grades.get((arm, r["task_id"]), {})
            w.writerow({"arm": arm, "task": r["task_id"], "track": r["track"], "attempt": r.get("attempt"),
                        "runner_class": r.get("failure_class") or "", "exit_code": pr.get("exit_code"),
                        "timed_out": pr.get("timed_out"), "wall_s": pr.get("wall_s"),
                        "model_requests": a.get("model_requests"), "input_tokens": a.get("input_tokens"),
                        "cached_tokens": a.get("cached_tokens"), "output_tokens": a.get("output_tokens"),
                        "deliverables": req - missing, "deliverables_required": req,
                        "grader_score": "" if g.get("score") is None else g["score"], "grader_note": g.get("note", "")})
