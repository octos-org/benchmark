#!/usr/bin/env python3
"""Turn the GAAC runner's summary.json files into one CSV row per run.

usage: python3 -I export_runs.py OUT.csv ARM=path/to/summary.json [ARM=...]

Only the counted fields are copied; task text, agent output and request
bodies are not in summary.json and are not read.
"""
import csv, json, sys

COLS = ["arm", "task", "run", "counted", "failure_class", "qualified", "quality_score",
        "wall_s", "exit_code", "timed_out", "model_requests", "input_tokens",
        "cached_tokens", "output_tokens", "token_cost_usd"]

def rows(arm, path):
    for r in json.load(open(path))["runs"]:
        a, p = r["accounting"], r["process"]
        yield {"arm": arm, "task": r["task_id"], "run": r["run_id"].split(".", 1)[1],
               "counted": r.get("counted"), "failure_class": r.get("failure_class") or "",
               "qualified": r.get("qualified"), "quality_score": r.get("quality_score"),
               "wall_s": p.get("wall_s"), "exit_code": p.get("exit_code"), "timed_out": p.get("timed_out"),
               "model_requests": a.get("model_requests"), "input_tokens": a.get("input_tokens"),
               "cached_tokens": a.get("cached_tokens"), "output_tokens": a.get("output_tokens"),
               "token_cost_usd": r.get("token_cost_usd")}

with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    for spec in sys.argv[2:]:
        arm, path = spec.split("=", 1)
        w.writerows(rows(arm, path))
