#!/bin/bash
# Apple-silicon Mac bench host: installs lima, colima, the docker CLI with its compose and buildx plugins, and uv into
# ~/.local and ~/.docker/cli-plugins, from their official releases, without sudo. Prints each tool's version.
set -euo pipefail
mkdir -p ~/.local/bin ~/.docker/cli-plugins ~/.local/src
cd ~/.local/src
# The whole answer is read before matching: a reader that stops early makes curl fail under pipefail.
tag() {
  local j; j=$(curl -fsSL "https://api.github.com/repos/$1/releases/latest")
  [[ $j =~ \"tag_name\":\ *\"([^\"]+)\" ]] && echo "${BASH_REMATCH[1]}"
}

T=$(tag lima-vm/lima); V=${T#v}
curl -fsSL -o lima.tgz "https://github.com/lima-vm/lima/releases/download/$T/lima-$V-Darwin-arm64.tar.gz"
tar -xzf lima.tgz -C ~/.local

T=$(tag abiosoft/colima)
curl -fsSL -o ~/.local/bin/colima "https://github.com/abiosoft/colima/releases/download/$T/colima-Darwin-arm64"
chmod +x ~/.local/bin/colima

D=$(curl -fsSL https://download.docker.com/mac/static/stable/aarch64/ | grep -o 'docker-[0-9][0-9.]*\.tgz' | sort -u | sort -t- -k2 -V | tail -1)
curl -fsSL -o docker.tgz "https://download.docker.com/mac/static/stable/aarch64/$D"
tar -xzf docker.tgz && cp docker/docker ~/.local/bin/docker

T=$(tag docker/compose)
curl -fsSL -o ~/.docker/cli-plugins/docker-compose "https://github.com/docker/compose/releases/download/$T/docker-compose-darwin-aarch64"
T=$(tag docker/buildx)
curl -fsSL -o ~/.docker/cli-plugins/docker-buildx "https://github.com/docker/buildx/releases/download/$T/buildx-$T.darwin-arm64"
chmod +x ~/.docker/cli-plugins/docker-compose ~/.docker/cli-plugins/docker-buildx

curl -fsSL -o uv.tgz "https://github.com/astral-sh/uv/releases/latest/download/uv-aarch64-apple-darwin.tar.gz"
tar -xzf uv.tgz && cp uv-aarch64-apple-darwin/uv uv-aarch64-apple-darwin/uvx ~/.local/bin/

export PATH=~/.local/bin:$PATH
limactl --version; colima version | head -1; docker --version; docker compose version; docker buildx version; uv --version
