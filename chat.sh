#!/usr/bin/env bash
set -eu
umask 077
cd "$(dirname "$0")"
if [[ ${1:-} == --web ]]; then
    shift
    exec python3 -m raspi_chan.web_search "$@"
fi
if [[ $# -gt 0 ]]; then
    printf '%s' "$*" | python3 -c 'from raspi_chan.web_search import generate; import sys; print(generate(sys.stdin.read()))'
    exit
fi
export LD_LIBRARY_PATH="$PWD/runtime"
exec runtime/llama-cli -m models/qwen2.5-0.5b-instruct-q4_k_m.gguf -ngl 0 -t 3 -c 1024 -n 128 --temp 0 --offline --grammar-file prompts/japanese.gbnf --chat-template-file prompts/japanese.jinja --system-prompt "自然な日本語で簡潔に答えてください。"
