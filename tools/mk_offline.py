"""Copy a localized Harbor dataset and limit the agent phase's network to the model API:
[agent] network_mode = "allowlist", allowed_hosts = [HOSTS]. Setup and the verifier keep the
task's own (public) network, so the judge sidecar and installs are untouched.
usage: mk_offline.py SRC DST [--cpus N] [--mem MB] [--only TASK] [--netcheck]
--netcheck replaces solution/solve.sh with a probe that records which hosts the agent phase reaches."""
import argparse, os, re, shutil

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--hosts", default="api.deepseek.com")
ap.add_argument("--cpus", type=int); ap.add_argument("--mem", type=int)
ap.add_argument("--only"); ap.add_argument("--netcheck", action="store_true")
a = ap.parse_args()
if os.path.exists(a.dst):
    raise SystemExit(f"{a.dst} exists")
tasks = [a.only] if a.only else sorted(d for d in os.listdir(a.src) if os.path.isfile(os.path.join(a.src, d, "task.toml")))
hosts = ", ".join(f'"{h}"' for h in a.hosts.split(","))
for t in tasks:
    shutil.copytree(os.path.join(a.src, t), os.path.join(a.dst, t), symlinks=True)
    p = os.path.join(a.dst, t, "task.toml")
    s = open(p).read()
    if "network_mode" in s:
        raise SystemExit(f"{p} already sets network_mode")
    s, n = re.subn(r"(?m)^\[agent\]\n", f'[agent]\nnetwork_mode = "allowlist"\nallowed_hosts = [{hosts}]\n', s)
    if n != 1:
        raise SystemExit(f"{p}: no single [agent] table")
    if a.cpus:
        s = re.sub(r"(?m)^cpus = \d+$", f"cpus = {a.cpus}", s)
    if a.mem:
        s = re.sub(r"(?m)^memory_mb = \d+$", f"memory_mb = {a.mem}", s)
    open(p, "w").write(s)
    if a.netcheck:
        probe = """#!/bin/bash
out=/logs/agent/netcheck.txt
for u in https://www.bing.com https://raw.githubusercontent.com https://codeforces.com https://github.com https://api.deepseek.com https://pypi.org/simple/ https://files.pythonhosted.org; do
  echo "$u -> $(curl -sS -m 15 -o /dev/null -w '%{http_code}' "$u" 2>&1 | tail -c 160)" >> $out
done
echo "http://judge:8081 -> $(curl -sS -m 10 -o /dev/null -w '%{http_code}' http://judge:8081/ 2>&1 | tail -c 160)" >> $out
printf '#include <cstdio>\\nint main(){return 0;}\\n' > /app/solution.cpp
"""
        sp = os.path.join(a.dst, t, "solution", "solve.sh")
        open(sp, "w").write(probe)
        os.chmod(sp, 0o755)
print(f"{len(tasks)} tasks -> {a.dst}")
