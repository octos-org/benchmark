#!/usr/bin/env bash
# Build an integration Octos worktree for x86_64 Linux against glibc 2.31, inside an emulated
# amd64 Debian bullseye container. SRC = an Octos worktree (required),
# OUT = output dir (default ./bin). Output: $OUT/octos
set -euo pipefail
SRC=${SRC:?set SRC to an Octos worktree}
OUT=${OUT:-./bin}
mkdir -p "$OUT"
HASH=$(git -C "$SRC" rev-parse --short=9 HEAD)
docker run --rm --platform linux/amd64 \
  -v "$SRC":/src \
  -v octos-hlb-cargo-registry:/usr/local/cargo/registry \
  -v octos-hlb-target:/target \
  -v "$OUT":/out \
  -e CARGO_TARGET_DIR=/target -e OCTOS_GIT_HASH="$HASH" -e OCTOS_BUILD_DATE="$(date -u +%F)" \
  -e CARGO_TERM_COLOR=never \
  -w /src rust:1-bullseye bash -c '
    set -e
    sed -i -e "s|deb.debian.org/debian-security|archive.debian.org/debian-security|g" -e "s|deb.debian.org/debian|archive.debian.org/debian|g" /etc/apt/sources.list; apt-get -qq -o Acquire::Check-Valid-Until=false update && apt-get install -y -qq --no-install-recommends clang libclang-dev perl pkg-config >/dev/null
    curl -fsSL https://github.com/Kitware/CMake/releases/download/v3.31.6/cmake-3.31.6-linux-x86_64.tar.gz | tar -xz -C /opt
    export PATH=/opt/cmake-3.31.6-linux-x86_64/bin:$PATH
    cmake --version | head -1; clang --version | head -1
    time cargo build --release --locked -p octos-cli --no-default-features --features api,impersonate
    cp /target/release/octos /out/octos && /out/octos --version'
