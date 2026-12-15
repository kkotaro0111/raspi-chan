#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
mkdir -p models
case "${1:-1.5}" in
  1.5) size=1.5; digest=6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e ;;
  0.5) size=0.5; digest=74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db ;;
  *) echo 'Usage: ./get_model.sh [0.5|1.5]' >&2; exit 1 ;;
esac
file="qwen2.5-${size}b-instruct-q4_k_m.gguf"
if [[ -f models/$file ]]; then
    echo "$digest  models/$file" | sha256sum -c -
    exit
fi
curl -q --proto '=https' --proto-redir '=https' -fsSL --retry 3 -C - "https://huggingface.co/Qwen/Qwen2.5-${size}B-Instruct-GGUF/resolve/main/$file" -o "models/$file.part"
echo "$digest  models/$file.part" | sha256sum -c -
mv "models/$file.part" "models/$file"
