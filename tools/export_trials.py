#!/usr/bin/env python3
"""Write one CSV row per trial for each Harbor job directory given.

usage (from the run host's work dir, next to analyze.py and capture/cc_compare.py):
    python3 -I export_trials.py OUT_DIR jobs/<job> [jobs/<job> ...]

It reads only result.json, the verifier's reward and stdout, and the agent's tool-call log, and writes
numbers: no prompts, no transcripts, no solutions. Scoring is the same as the reports':
- Terminal-Bench 2.1: analyze.load_trials (pass / fail / infra; a trial that reached the task's answer
  key online is a fail whatever its reward; a timeout without a reward is a fail).
- AlgoTune and Frontier-CS: capture/cc_compare.py (a trial whose provider refused for lack of balance,
  HTTP 402, or that ended in an exception before using any tokens, is marked lost and left out).
Costs are recomputed from the token counts at two price lists (USD per million tokens, uncached input /
cached input / output): DeepSeek's off-peak list price for deepseek-flash (0.15 / 0.003 / 0.60) and the
Harness Leaderboard's (0.20 / 0.006 / 0.60).
"""
import csv
import json
import os
import re
import sys
import types
from pathlib import Path

HERE = Path.cwd()
PRICES = {"official": (0.15, 0.003, 0.60), "board": (0.20, 0.006, 0.60)}
WEB_OCTOS = {"web_search", "web_fetch", "browser", "deep_search", "site_crawl"}
WEB_CC = {"WebSearch", "WebFetch"}
# AlgoTune trials whose final solver returns a remembered answer when the verifier repeats a problem
# (checked by eye; see algotune/README.md). They are counted as 1.0x in the adjusted score.
ANSWER_CACHED = {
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
FIELDS = [
    "benchmark", "job", "trial", "task", "harness", "harness_version", "model", "started_at",
    "status", "reward", "score", "timeout", "exception", "answer_key", "answer_cached",
    "raw_speedup", "invalid_solution", "llm_calls", "workflow_tool_enabled", "workflow_script_calls",
    "web_tool_calls", "agent_seconds", "input_tokens", "cached_tokens", "output_tokens",
    "cost_official_usd", "cost_board_usd", "octos_bin_sha",
]


def load_cc_compare():
    """capture/cc_compare.py runs main() at import; load its functions without that last call."""
    src = (HERE / "capture" / "cc_compare.py").read_text(encoding="utf-8").rstrip()
    assert src.endswith("main()")
    mod = types.ModuleType("cc_compare")
    exec(compile(src[: -len("main()")], "cc_compare.py", "exec"), mod.__dict__)
    return mod


def costs(inp, hit, out):
    inp, hit, out = inp or 0, hit or 0, out or 0
    return {f"cost_{k}_usd": round(((inp - hit) * a + hit * b + out * c) / 1e6, 6)
            for k, (a, b, c) in PRICES.items()}


def octos_tool_counts(trial: Path, analyze):
    """(workflow_script calls, web tool calls) from Octos's session log and context ledger. A run killed at
    the time limit can miss calls there, so workflow_script calls are also counted from the per-call
    `tool_names=` lines in Octos's stderr log, and the larger count is kept."""
    wf = web = 0
    for _, name, args in analyze.tool_calls(trial):
        if name == "run_tool":  # the fixed dispatcher: {"name": <tool>, "arguments": {...}}
            try:
                inner = args if isinstance(args, dict) else json.loads(args or "{}")
                name = inner.get("name") or name
            except ValueError:
                pass
        wf += name == "workflow_script"
        web += name in WEB_OCTOS
    log = trial / "agent" / "octos.stderr.log"
    if log.is_file():
        names = re.findall(r"tool_names=(\S*)", log.read_text(errors="replace"))
        wf = max(wf, sum(n.count("workflow_script") for n in names))
    return wf, web


def cc_web_calls(trial: Path):
    n = 0
    log = trial / "agent" / "claude-code.txt"
    if not log.is_file():
        return None
    for line in log.read_text(errors="replace").splitlines():
        if '"tool_use"' not in line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        for c in (o.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in WEB_CC:
                n += 1
    return n


def bench_of(job: Path):
    names = [p.name for p in job.glob("*__*")]
    if any(n.startswith("algotune-") for n in names):
        return "algotune"
    if any(n.startswith("frontier-cs-") for n in names):
        return "frontiercs"
    return "tb21"


def common(trial: Path):
    r = json.loads((trial / "result.json").read_text())
    ai = r.get("agent_info") or {}
    ar = r.get("agent_result") or {}
    meta = ar.get("metadata") or {}
    return r, {
        "harness": ai.get("name"),
        "harness_version": ai.get("version"),
        "model": (ai.get("model_info") or {}).get("name"),
        "started_at": r.get("started_at"),
        "llm_calls": meta.get("llm_calls"),
        "workflow_tool_enabled": meta.get("workflow_scripts"),
        "octos_bin_sha": meta.get("octos_bin_sha"),
        "input_tokens": ar.get("n_input_tokens"),
        "cached_tokens": ar.get("n_cache_tokens"),
        "output_tokens": ar.get("n_output_tokens"),
    }


def tool_columns(trial: Path, harness, analyze):
    if harness == "octos" and analyze is not None:
        wf, web = octos_tool_counts(trial, analyze)
        return {"workflow_script_calls": wf, "web_tool_calls": web}
    if harness == "claude-code":
        return {"workflow_script_calls": None, "web_tool_calls": cc_web_calls(trial)}
    return {}


def export_tb21(job: Path, analyze):
    rows = []
    for t in analyze.load_trials([job], max_attempts=None):
        trial = job / t["trial"]
        _, c = common(trial)
        row = dict(c, benchmark="tb21", job=job.name, trial=t["trial"], task=t["task"],
                   status=t["verdict"], reward=t["reward"],
                   score=1 if t["verdict"] == "pass" else 0 if t["verdict"] == "fail" else None,
                   timeout=t["timeout"], exception=t["exception"], answer_key=bool(t["answer_key"]),
                   agent_seconds=None if t["agent_s"] is None else round(t["agent_s"], 1))
        row.update(costs(c["input_tokens"], c["cached_tokens"], c["output_tokens"]))
        row.update(tool_columns(trial, c["harness"], analyze))
        rows.append(row)
    return rows


def export_scored(job: Path, bench, cc, analyze):
    rows = []
    for tdir in sorted(job.glob("*__*")):
        if not (tdir / "result.json").is_file():
            continue
        d = cc.trial(str(tdir), bench)
        r, c = common(tdir)
        # Trial names cut long task names short; result.json keeps the full one ("algotune-<task>",
        # "<org>/frontier-cs-<n>").
        task = re.sub(r"^(.*/)?(algotune-|frontier-cs-)", "", r.get("task_name") or "") or d["task"]
        if cc.refused_at(str(tdir)):
            status = "lost_http_402"
        elif d["exception"] and not sum(d["tokens"]):
            status = "lost_before_start"
        else:
            status = "scored"
        row = dict(c, benchmark=bench, job=job.name, trial=d["trial"], task=task, status=status,
                   reward=d["reward"], score=round(d["value"], 6) if d["value"] is not None else None,
                   timeout=d["exception"] == "AgentTimeoutError", exception=d["exception"],
                   agent_seconds=None if d["agent_s"] is None else round(d["agent_s"], 1))
        if bench == "algotune":
            out = tdir / "verifier" / "test-stdout.txt"
            text = out.read_text(errors="replace") if out.is_file() else ""
            m = re.findall(r"Raw Speedup:\s*([0-9.eE+-]+)", text)
            row["raw_speedup"] = float(m[-1]) if m else None
            row["invalid_solution"] = "Invalid solution detected" in text
            row["answer_cached"] = tdir.name in ANSWER_CACHED
        row.update(costs(c["input_tokens"], c["cached_tokens"], c["output_tokens"]))
        row.update(tool_columns(tdir, c["harness"], analyze))
        rows.append(row)
    return rows


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(HERE))
    try:
        import analyze  # Terminal-Bench scoring and Octos tool-call reader
    except ImportError:
        analyze = None
    cc = None
    for j in sys.argv[2:]:
        job = Path(j)
        bench = bench_of(job)
        if bench == "tb21":
            rows = export_tb21(job, analyze)
        else:
            cc = cc or load_cc_compare()
            rows = export_scored(job, bench, cc, analyze)
        with open(out_dir / f"{job.name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            for row in sorted(rows, key=lambda r: (r["task"], r["started_at"] or "")):
                w.writerow(row)
        print(f"{job.name}: {bench}, {len(rows)} trials", file=sys.stderr)


if __name__ == "__main__":
    main()
