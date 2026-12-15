#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
[[ "$(uname -m)" == aarch64 ]] || { echo 'ARM64 Linux required' >&2; exit 1; }
[[ ! -e runtime && ! -L runtime ]] || { echo 'runtime already exists' >&2; exit 1; }
work=$(mktemp -d .runtime.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
curl -q --proto '=https' --proto-redir '=https' -fsSL --retry 2 https://github.com/ggml-org/llama.cpp/releases/download/b13304/llama-b13304-bin-ubuntu-arm64.tar.gz -o "$work/runtime.tar.gz"
echo "4b7fc8c3cc08d5d9afbdc7036ad7e79e1dce1c2cfd4e0717d083b8bc7ca5a882  $work/runtime.tar.gz" | sha256sum -c -
mkdir "$work/bin"
tar xzf "$work/runtime.tar.gz" --no-same-owner -C "$work/bin" --strip-components=1
mv -T "$work/bin" runtime
