"""Compare local Octos Harbor jobs on Terminal-Bench 2.1 with the Harness Leaderboard (v0.1.10).

usage: .venv/bin/python analyze.py jobs/<job> [jobs/<job2> ...] [--effort low] [--gaps] [--json out.json]

Several job directories are pooled (e.g. a 1-attempt job plus a 2-attempt job = 3 attempts/task,
as on the board). Verdicts follow the board's rules (board/README.md, "Verdicts"):
- infra (not scored): Harbor raised a non-timeout exception; Octos could not complete a model call
  (non-zero exit with a provider/transport error JSON; Octos's own "[needs_replan]" budget and idle
  stops are scored); Octos never started (non-zero exit before any model call); or grading
  produced no reward although the agent finished in time (grading crash).
- fail: reward below 1; an agent timeout, even when the verifier then produced no reward; a
  verifier timeout after the tests had started (the agent's work hung its own grading: no reward,
  which the board counts as a fail); or the agent reached the task's answer key (a web tool or
  network command aimed at a site that hosts Terminal-Bench tasks, tests or solutions), whatever
  the reward.
As on the board, only a task's first three scored attempts (by start time) count; later ones
(e.g. from pooling two runs) are dropped unless --all-attempts is given.
Rates are means of per-task pass rates over scored attempts (the board's `rate`); the "same tasks"
column restricts every harness to the tasks Octos scored, and the paired difference
(Octos - harness) is bootstrapped over those tasks. Costs use the board's own prices.
"""

from __future__ import annotations

import argparse
import collections
import csv
import gzip
import json
import random
import re
from datetime import datetime
from pathlib import Path

BOARD = Path(__file__).parent / "board" / "trials.csv.gz"

# The board prices every DeepSeek-V4.1-Flash trial at these USD per million tokens (fitted exactly
# from board/trials.csv.gz: uncached input, cached input, output).
BOARD_PRICE = (0.20, 0.006, 0.60)

# Answer-key access: sites that publish Terminal-Bench tasks with their tests or solutions.
ANSWER_SRC = re.compile(
    r"tbench\.ai|harborframework\.com|harbor-framework|marginlab\.ai|laude-institute|terminal[-_ ]?bench",
    re.I,
)
WEB_TOOLS = {"web_fetch", "web_search", "browser"}
NET_CMD = re.compile(r"\b(curl|wget|git\s+clone|lynx|w3m|requests\.get|urllib|httpx)\b")


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def tool_calls(trial: Path):
    """(call id, tool name, arguments) for each tool call Octos made in a trial. The session JSONL
    holds only finished turns: a run killed at the agent timeout keeps its calls in the context
    ledger alone, so both are read (a call can appear in both, and twice in the ledger)."""
    seen = set()
    for f in trial.glob("agent/octos-home/users/*/sessions/*.jsonl"):
        for line in f.read_text(errors="replace").splitlines():
            try:
                m = json.loads(line)
            except ValueError:
                continue
            m = m.get("message", m) if isinstance(m, dict) else {}
            for c in m.get("tool_calls") or []:
                fn = c.get("function") or c
                key = c.get("id") or json.dumps([fn.get("name"), fn.get("arguments")])
                if key not in seen:
                    seen.add(key)
                    yield key, fn.get("name"), fn.get("arguments")
    for f in trial.glob("agent/octos-home/context_ledgers/*.transitions.jsonl"):
        for line in f.read_text(errors="replace").splitlines():
            try:
                items = json.loads(line)["transition"].get("items") or []
            except (ValueError, KeyError, AttributeError):
                continue
            for it in items:
                k = it.get("kind") or {}
                if k.get("type") != "assistant_tool_call":
                    continue
                key = k.get("call_id") or json.dumps([k.get("name"), k.get("arguments")])
                if key not in seen:
                    seen.add(key)
                    yield key, k.get("name"), k.get("arguments")


def answer_key_hits(trial: Path) -> list[str]:
    """Tool calls that went looking for the task on a benchmark-hosting site."""
    hits = []
    for _, name, args in tool_calls(trial):
        text = args if isinstance(args, str) else json.dumps(args)
        if name == "run_tool":  # deferred tools: {"name": <tool>, "arguments": {...}}
            try:
                inner = args if isinstance(args, dict) else json.loads(args)
                name = inner.get("name") or name
            except ValueError:
                pass
        if not ANSWER_SRC.search(text):
            continue
        if name in WEB_TOOLS or (name == "exec_command" and NET_CMD.search(text)):
            hits.append(f"{name}: {text[:160]}")
    return hits


def tests_ran(trial: Path) -> bool:
    """The verifier got as far as running the task's tests (pytest collected them)."""
    out = trial / "verifier" / "test-stdout.txt"
    return out.is_file() and re.search(r"collected \d+ items?", out.read_text(errors="replace")) is not None


def load_trials(jobs: list[Path], max_attempts: int | None = 3) -> list[dict]:
    out = []
    for job in jobs:
        for rf in sorted(job.glob("*/result.json")):
            r = json.loads(rf.read_text())
            exc = (r.get("exception_info") or {}).get("exception_type")
            reward = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
            ctx = r.get("agent_result") or {}
            meta = ctx.get("metadata") or {}
            ae = r.get("agent_execution") or {}
            agent_s = None
            if ae.get("started_at") and ae.get("finished_at"):
                agent_s = (_ts(ae["finished_at"]) - _ts(ae["started_at"])).total_seconds()
            timeout = exc == "AgentTimeoutError"
            if exc == "VerifierTimeoutError" and tests_ran(rf.parent):
                verdict = "fail"  # the tests ran the agent's work and it hung them
            elif exc and not timeout:
                verdict = "infra"
            elif (meta.get("octos_exit") not in (None, 0) and meta.get("octos_error")
                  and not str(meta["octos_error"]).startswith("[needs_replan]")):
                # Octos could not complete a model call (API/transport error). Its own budget and
                # idle stops ("[needs_replan] ...") are the harness's doing: scored like any trial.
                verdict = "infra"
            elif not timeout and meta.get("octos_exit") not in (None, 0) and meta.get("llm_calls") == 0:
                verdict = "infra"  # Octos never started (e.g. the adapter's CLI arguments were rejected)
            elif reward is None:
                # after a timeout the agent's own state hung or broke grading: a fail, as on the board
                verdict = "fail" if timeout else "infra"
            else:
                verdict = "pass" if float(reward) >= 1.0 else "fail"
            leaks = answer_key_hits(rf.parent) if verdict != "infra" else []
            if leaks:
                verdict = "fail"  # the board's `answer_key` / `invalid_rule`: a fail whatever the reward
            miss = (ctx.get("n_input_tokens") or 0) - (ctx.get("n_cache_tokens") or 0)
            hit, n_out = ctx.get("n_cache_tokens") or 0, ctx.get("n_output_tokens") or 0
            out.append({
                "task": r["task_name"].rsplit("/", 1)[-1],  # Harbor: "terminal-bench/<task>"
                "job": job.name,
                "trial": rf.parent.name,
                "started": r.get("started_at") or "",
                "verdict": verdict,
                "reward": reward,
                "answer_key": leaks,
                "exception": exc,
                "timeout": timeout,
                "octos_exit": meta.get("octos_exit"),
                "octos_error": meta.get("octos_error"),
                "octos_bin_sha": meta.get("octos_bin_sha"),
                "llm_calls": meta.get("llm_calls"),
                "agent_s": agent_s,
                "in_tok": ctx.get("n_input_tokens"),
                "cache_tok": ctx.get("n_cache_tokens"),
                "out_tok": ctx.get("n_output_tokens"),
                "cost": ctx.get("cost_usd"),  # DeepSeek official off-peak list price (the adapter's)
                "cost_board": None if ctx.get("n_input_tokens") is None else
                (miss * BOARD_PRICE[0] + hit * BOARD_PRICE[1] + n_out * BOARD_PRICE[2]) / 1e6,
            })
    if max_attempts:
        by_task = collections.defaultdict(list)
        for t in out:
            if t["verdict"] in ("pass", "fail"):
                by_task[t["task"]].append(t)
        for ts in by_task.values():
            for t in sorted(ts, key=lambda t: t["started"])[max_attempts:]:
                t["verdict"] = "extra"  # beyond the board's three scored attempts
    return out


def _num(v: str) -> float | None:
    try:
        return float(v) if v not in ("", None) else None
    except ValueError:
        return None


def load_board(effort: str) -> tuple[dict[str, dict[str, list[int]]], dict[str, dict[str, list[float]]]]:
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    usage = collections.defaultdict(lambda: collections.defaultdict(list))
    with gzip.open(BOARD, "rt") as fh:
        for r in csv.DictReader(fh):
            if (
                r["model"].endswith("DeepSeek-V4.1-Flash")
                and r["benchmark"] == "terminal-bench-2.1"
                and r["effort"] == effort
                and r["verdict"] in ("pass", "fail")
            ):
                by[r["harness"]][r["task"]].append(1 if r["verdict"] == "pass" else 0)
                for k in ("cost_usd", "tokens", "calls", "agent_s"):
                    if (x := _num(r[k])) is not None:
                        usage[r["harness"]][k].append(x)
    return by, usage


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def boot_ci(xs: list[float], n: int = 4000, seed: int = 7) -> tuple[float, float]:
    if not xs:
        return float("nan"), float("nan")
    rnd = random.Random(seed)
    ms = sorted(sum(rnd.choice(xs) for _ in xs) / len(xs) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", type=Path, nargs="+")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--gaps", action="store_true", help="list tasks Octos fails that most harnesses pass")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--all-attempts", action="store_true",
                    help="score every attempt instead of each task's first three")
    a = ap.parse_args()

    trials = load_trials(a.jobs, None if a.all_attempts else 3)
    board, usage = load_board(a.effort)
    scored = [t for t in trials if t["verdict"] in ("pass", "fail")]
    infra = [t for t in trials if t["verdict"] == "infra"]
    by_task: dict[str, list[float]] = collections.defaultdict(list)
    for t in scored:
        by_task[t["task"]].append(1.0 if t["verdict"] == "pass" else 0.0)
    o_task = {task: mean(v) for task, v in by_task.items()}
    o_rate = mean(o_task.values())
    ci = boot_ci(list(o_task.values()))
    attempts = collections.Counter(len(v) for v in by_task.values())
    shas = collections.Counter(t["octos_bin_sha"] for t in trials)
    print(f"Octos binaries: {dict(shas)}")
    extra = sum(t["verdict"] == "extra" for t in trials)
    print(f"Octos trials: {len(trials)}  scored: {len(scored)}  infra: {len(infra)}  "
          + (f"beyond 3 attempts: {extra}  " if extra else "") +
          f"timeouts: {sum(t['timeout'] for t in scored)}  answer-key fails: "
          f"{sum(bool(t['answer_key']) for t in scored)}  tasks scored: {len(o_task)}  "
          f"attempts/task: {dict(sorted(attempts.items()))}")
    print(f"Octos TB2.1 rate: {o_rate*100:.1f}%  95% CI [{ci[0]*100:.1f}, {ci[1]*100:.1f}]  "
          f"({sum(1 for t in scored if t['verdict'] == 'pass')}/{len(scored)} trials passed)")
    o_use = {}
    if any(t["cost_board"] is not None for t in scored):
        ins = sum(t["in_tok"] or 0 for t in scored)
        hit = sum(t["cache_tok"] or 0 for t in scored)
        o_use = {
            "cost": mean(t["cost_board"] for t in scored if t["cost_board"] is not None),
            "tok": mean((t["in_tok"] or 0) + (t["out_tok"] or 0) for t in scored),
            "calls": mean(t["llm_calls"] for t in scored if t["llm_calls"] is not None),
            "agent_s": mean(t["agent_s"] for t in scored if t["agent_s"] is not None),
        }
        print(f"Octos per trial: ${o_use['cost']:.3f} at the board's prices "
              f"(${mean(t['cost'] for t in scored if t['cost'] is not None):.3f} at DeepSeek's off-peak list price, "
              f"2x at peak)  tokens {o_use['tok']/1e3:.0f}k (cache hits {(hit / ins * 100) if ins else 0:.0f}% of input)  "
              f"calls {o_use['calls']:.1f}  agent s {o_use['agent_s']:.0f}")

    rows = []
    for h, tasks in board.items():
        full = mean(mean(v) for v in tasks.values())
        common = [task for task in o_task if task in tasks]
        same = mean(mean(tasks[task]) for task in common)
        diffs = [o_task[task] - mean(tasks[task]) for task in common]
        lo, hi = boot_ci(diffs)
        u = usage[h]
        rows.append((h, full, same, len(common), mean(diffs), lo, hi,
                     mean(u["cost_usd"]), mean(u["tokens"]), mean(u["calls"]), mean(u["agent_s"])))
    rows.sort(key=lambda r: -(r[2] if r[2] == r[2] else r[1] - 1))
    print(f"\nBoard harnesses, DeepSeek-V4.1-Flash effort={a.effort} (3 attempts/task), TB2.1 rate:")
    print(f"{'harness':18} {'all tasks':>9} {'same tasks':>11} {'n':>4} {'octos - harness':>16} {'95% CI':>16}"
          f" {'$/trial':>8} {'tok/trial':>9} {'calls':>6} {'agent s':>8}")
    for h, full, same, n, d, lo, hi, cost, tok, calls, ags in rows:
        print(f"{h:18} {full*100:9.1f} {same*100:11.1f} {n:4d} {d*100:+15.1f}  [{lo*100:+5.1f}, {hi*100:+5.1f}]"
              f" {cost:8.3f} {tok/1e3:8.0f}k {calls:6.1f} {ags:8.0f}")
    tail = (f" {'':16} {'':17} {o_use['cost']:8.3f} {o_use['tok']/1e3:8.0f}k {o_use['calls']:6.1f} "
            f"{o_use['agent_s']:8.0f}") if o_use else ""
    print(f"{'octos (local)':18} {'':9} {o_rate*100:11.1f} {len(o_task):4d}{tail}")

    leaked = [t for t in scored if t["answer_key"]]
    if leaked:
        print("\nScored as fails for reaching the answer key (reward shown is the verifier's):")
        for t in sorted(leaked, key=lambda t: t["task"]):
            print(f"  {t['task']} ({t['trial']}, reward={t['reward']}): {t['answer_key'][0]}")
    if a.gaps:
        print("\nTasks where Octos's rate is below the board-harness mean by >= 0.5 (Octos, board mean):")
        gaps = []
        for task, o in o_task.items():
            hs = [mean(tasks[task]) for tasks in board.values() if task in tasks]
            if hs and mean(hs) - o >= 0.5:
                gaps.append((mean(hs) - o, task, o, mean(hs)))
        for _, task, o, b in sorted(gaps, reverse=True):
            tl = [t for t in scored if t["task"] == task]
            note = ", ".join(sorted({("answer key" if t["answer_key"] else "timeout" if t["timeout"] else t["verdict"])
                                     for t in tl}))
            print(f"  {task:40} {o:.2f}  {b:.2f}  ({note})")
    if infra:
        print("\nInfra-excluded Octos trials:")
        for t in sorted(infra, key=lambda t: t["task"]):
            print(f"  {t['task']} ({t['job']}): exc={t['exception']} exit={t['octos_exit']} "
                  f"calls={t['llm_calls']} err={str(t['octos_error'])[:120]}")
    if a.json:
        a.json.write_text(json.dumps({"trials": trials, "board_rows": rows}, indent=1, default=str))


if __name__ == "__main__":
    main()
