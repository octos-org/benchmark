# Shared tools

**Where to run them:**
- `summarize.py` runs in this repository, on the CSVs.
- The others read Harbor job folders and run from the run host's work folder, `~/hlb-local`, which holds `jobs/`. Run them with `python3 -I`.

| Script | What it does |
|---|---|
| `summarize.py` | Recomputes the headline tables and paired comparisons in the [top-level README](../README.md) from `*/results/*.csv`. |
| `export_trials.py` | Writes one CSV row per trial for each job folder given: `export_trials.py OUT_DIR jobs/<job>...`. It writes numbers only, with no prompts, transcripts or solutions. It reuses the scoring of `analyze.py` (Terminal-Bench) and `cc_compare.py` (AlgoTune, Frontier-CS), which it expects at `./analyze.py` and `./capture/cc_compare.py`. |
| `cc_compare.py` | Compares any Harbor agents on AlgoTune or Frontier-CS: score, lost trials, timeouts, time, tokens, cost at two price lists, and paired per-task differences with a bootstrap. Usage: `--bench algotune\|frontiercs --arm NAME=job[,job] --arm ...`. |
| `quota_hits.py` | Lists trials whose model calls were refused for lack of balance (HTTP 402), with the time of the first refusal. |
| `mk_offline.py` | Copies a dataset and limits each task's agent phase to an allowlist of hosts (`[agent] network_mode = "allowlist"`). `--netcheck` swaps in a probe that records which hosts the agent phase can reach. |
| `offline_queue.sh` | The queue that ran the web-blocked Frontier-CS and AlgoTune rounds, all three arms side by side. |
| `octos_web.py`, `cc_web.py` | Every web-tool call in Octos or Claude Code trials, with what came back. |
| `shell_net.py`, `shell_net_out.py` | Shell commands that reach for the internet (`curl`, `wget`, `git clone`, `pip download`, Python `requests` or `urllib`), and whether they got through. |
| `online_split.py` | Per arm: which trials went online, by web tool or shell, and their mean score against the trials that stayed offline. |

Benchmark-specific scripts are in each benchmark's `scripts/` folder.
