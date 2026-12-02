#!/usr/bin/env bash
set -euo pipefail
cd ~/hlb-local
rm -rf src octos-src.tar.gz   # local Mac build is used instead
if [ ! -d tb21/.git ]; then
  git init -q tb21 && git -C tb21 remote add origin https://github.com/harbor-framework/terminal-bench-2-1.git
  git -C tb21 fetch -q --depth 1 origin d49e28f1e4ddd13d289e85a5f312a66750951932 && git -C tb21 checkout -q FETCH_HEAD
fi
echo "tb21 at $(git -C tb21 rev-parse --short HEAD)"
grep -h -E "^[[:space:]]*docker_image[[:space:]]*=" tb21/tasks/*/task.toml | awk -F"\"" "{print \$2}" | grep -v -E "/qemu-(startup|alpine-ssh):" | sort -u > logs/tb21-images.txt
echo "images to pull: $(wc -l < logs/tb21-images.txt)"
mkdir -p .tools && curl -fsSL https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-unknown-linux-gnu.tar.gz | tar -xz -C .tools --strip-components=1
.tools/uv --version
.tools/uv venv -q --python 3.12 .venv && .tools/uv pip install -q --python .venv/bin/python "harbor==0.24.0"
.venv/bin/harbor --version
xargs -P 8 -n 1 docker pull -q < logs/tb21-images.txt > logs/prepull.log 2>&1 || true
n=0; while read img; do docker image inspect "$img" >/dev/null 2>&1 && n=$((n+1)); done < logs/tb21-images.txt
echo "SETUP DONE: images present $n/$(wc -l < logs/tb21-images.txt)"
