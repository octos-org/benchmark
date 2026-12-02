#!/usr/bin/env bash
# Build one Octos bench binary (2026-11-30, step 2/3 A/B). Same container and flags as build-octos-linux.sh, but the source
# and output directories are arguments, and the build runs at low priority with a CPU cap so it can share the host
# with a running benchmark. The cargo target volume is shared, so dependency builds are reused.
# 2026-12-01 fix: every tree is mounted at /src and shares /target, so cargo judged freshness by mtime alone and
# reused the previous tree's compiled crates when this tree's files were older (the first step 2/3 A/B ran the
# baseline code in all three arms). Touching the tree first makes every workspace crate rebuild from THIS source.
# usage: build-x.sh <name>   (source ~/hlb-local/src-<name>, binary ~/hlb-local/bin-<name>/octos)
set -euo pipefail
NAME=$1; SRC=$HOME/hlb-local/src-$NAME; OUT=$HOME/hlb-local/bin-$NAME; JOBS=${JOBS:-16}
mkdir -p "$OUT"
HASH=$(cat "$SRC/.bench-commit")
find "$SRC" -type f -not -path '*/.git/*' -exec touch {} +
nice -n 19 docker run --rm --cpus="$JOBS" --cpu-shares=128 \
  -v "$SRC":/src \
  -v octos-hlb-cargo-registry:/usr/local/cargo/registry \
  -v octos-hlb-target:/target \
  -v "$OUT":/out \
  -e CARGO_TARGET_DIR=/target -e OCTOS_GIT_HASH="$HASH" -e OCTOS_BUILD_DATE="$(date -u +%F)" \
  -e CARGO_TERM_COLOR=never \
  -w /src rust:1-bullseye bash -c "
    set -e
    sed -i -e \"s|deb.debian.org/debian-security|archive.debian.org/debian-security|g\" -e \"s|deb.debian.org/debian|archive.debian.org/debian|g\" /etc/apt/sources.list; apt-get -qq -o Acquire::Check-Valid-Until=false update && apt-get install -y -qq --no-install-recommends clang libclang-dev perl pkg-config >/dev/null
    curl -fsSL https://github.com/Kitware/CMake/releases/download/v3.31.6/cmake-3.31.6-linux-x86_64.tar.gz | tar -xz -C /opt
    export PATH=/opt/cmake-3.31.6-linux-x86_64/bin:\$PATH
    time cargo build -j $JOBS --release --locked -p octos-cli --no-default-features --features api,impersonate
    cp /target/release/octos /out/octos && /out/octos --version"
sha256sum "$OUT/octos" | cut -c1-12
