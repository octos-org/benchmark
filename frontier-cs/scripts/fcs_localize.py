"""Make a local copy of the Harbor Frontier-CS dataset with a prebuilt judge image.

usage: python -I fcs_localize.py <downloaded dataset dir> <output dir> <judge image>
         [--judge-platform linux/arm64] [--judge-workers 4] [--cpus N] [--memory-mb M]
The defaults are an Apple-silicon host's (colima with Rosetta); EC2 (x86_64) passes --judge-platform linux/amd64
--judge-workers 8. Each task is copied unchanged except:
- environment/docker-compose.yaml:
  - main runs as linux/amd64 (through Rosetta on Apple silicon), so the x86_64 Octos build and Relax JIT bundle run in it
    unchanged;
  - judge uses the prebuilt image instead of building ${FRONTIER_CS_ALGORITHMIC_PATH} (a 2.1 GB context) for every
    trial, on --judge-platform (native on each host, so its timings are native), with --judge-workers workers (the
    task's own is 8; the Apple-silicon host runs 4, as a few trials share a 10-CPU VM).
  The problems folder is still mounted from ${FRONTIER_CS_ALGORITHMIC_PATH}/problems/<id>.
- task.toml, only when --cpus or --memory-mb is given: the [environment] cpus or memory_mb the task container gets
  (the task's own are 2 and 4096).
- tests/evaluate.py writes its detailed judge result to judge_result.json instead of reward.json: Harbor 0.24 reads
  reward.json first and refuses one with non-numeric values ("status": "done"), so the trial then falls back to
  reward.txt, which holds the same reward.
"""
import argparse
import os
import re
import shutil
import sys

import yaml

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("image")
ap.add_argument("--judge-platform", default="linux/arm64")
ap.add_argument("--judge-workers", type=int, default=4)
ap.add_argument("--cpus", type=int)
ap.add_argument("--memory-mb", type=int)
a = ap.parse_args()
if os.path.exists(a.out):
    sys.exit(f"{a.out} exists; remove it first")
shutil.copytree(a.src, a.out, symlinks=False)


def set_environment(toml, key, value, task):
    """`key = <number>` in the [environment] table of task.toml `toml` set to `value`; it must be there once."""
    head = toml.index("\n[environment]\n")
    end = toml.find("\n[", head + 1)
    end = len(toml) if end < 0 else end
    table = toml[head:end]
    pattern = re.compile(rf"^{key} = \d+$", re.M)
    assert len(pattern.findall(table)) == 1, (task, key)
    return toml[:head] + pattern.sub(f"{key} = {value}", table) + toml[end:]


n = 0
for task in sorted(os.listdir(a.out)):
    p = os.path.join(a.out, task, "environment", "docker-compose.yaml")
    if not os.path.isfile(p):
        continue
    with open(p) as f:
        doc = yaml.safe_load(f)
    services = doc["services"]
    main, judge = services["main"], services["judge"]
    build = judge.pop("build")
    assert build == {"context": "${FRONTIER_CS_ALGORITHMIC_PATH}"}, (task, build)
    main["platform"] = "linux/amd64"
    judge["image"] = a.image
    judge["pull_policy"] = "never"
    judge["platform"] = a.judge_platform
    env = judge.setdefault("environment", {})
    env["JUDGE_WORKERS"] = str(a.judge_workers)
    env["GJ_PARALLELISM"] = str(a.judge_workers)
    with open(p, "w") as f:
        yaml.safe_dump(doc, f, sort_keys=False)
    if a.cpus is not None or a.memory_mb is not None:
        t = os.path.join(a.out, task, "task.toml")
        with open(t) as f:
            toml = f.read()
        if a.cpus is not None:
            toml = set_environment(toml, "cpus", a.cpus, task)
        if a.memory_mb is not None:
            toml = set_environment(toml, "memory_mb", a.memory_mb, task)
        with open(t, "w") as f:
            f.write(toml)
    e = os.path.join(a.out, task, "tests", "evaluate.py")
    with open(e) as f:
        code = f.read()
    old = 'REWARD_JSON = Path("/logs/verifier/reward.json")'
    assert code.count(old) == 1, (task, "REWARD_JSON")
    with open(e, "w") as f:
        f.write(code.replace(old, 'REWARD_JSON = Path("/logs/verifier/judge_result.json")'))
    n += 1
print(f"{n} tasks written to {a.out} (judge {a.image} on {a.judge_platform}, {a.judge_workers} workers; "
      f"cpus {a.cpus or 'unchanged'}, memory_mb {a.memory_mb or 'unchanged'})")
