#!/usr/bin/env bash
# Native x86_64 build of the bench source in ~/hlb-local/src-wf against glibc 2.31 (Debian bullseye),
# same steps as the Mac-side build-octos-linux.sh. Output: ~/hlb-local/bin-wf/octos
set -euo pipefail
HASH=$(cat ~/hlb-local/src-wf/.bench-commit)
docker run --rm \
  -v ~/hlb-local/src-wf:/src \
  -v octos-hlb-cargo-registry:/usr/local/cargo/registry \
  -v octos-hlb-target:/target \
  -v ~/hlb-local/bin-wf:/out \
  -e CARGO_TARGET_DIR=/target -e OCTOS_GIT_HASH="$HASH" -e OCTOS_BUILD_DATE="$(date -u +%F)" \
  -e CARGO_TERM_COLOR=never \
  -w /src rust:1-bullseye bash -c "
    set -e
    sed -i -e \"s|deb.debian.org/debian-security|archive.debian.org/debian-security|g\" -e \"s|deb.debian.org/debian|archive.debian.org/debian|g\" /etc/apt/sources.list; apt-get -qq -o Acquire::Check-Valid-Until=false update && apt-get install -y -qq --no-install-recommends clang libclang-dev perl pkg-config >/dev/null
    curl -fsSL https://github.com/Kitware/CMake/releases/download/v3.31.6/cmake-3.31.6-linux-x86_64.tar.gz | tar -xz -C /opt
    export PATH=/opt/cmake-3.31.6-linux-x86_64/bin:\$PATH
    rustc --version; cmake --version | head -1; clang --version | head -1
    time cargo build -j 56 --release --locked -p octos-cli --no-default-features --features api,impersonate
    cp /target/release/octos /out/octos && /out/octos --version"
