#!/usr/bin/env bash
# 下载 spaCy 英文小模型 wheel，供 Dockerfile.kokoro 离线安装（不访问 GitHub）。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/docker/vendor/en_core_web_sm-3.8.0-py3-none-any.whl"
mkdir -p "$(dirname "$OUT")"

if [[ -f "$OUT" ]] && [[ "$(wc -c < "$OUT")" -gt 1000000 ]]; then
  echo "==> spacy wheel already present: $OUT"
  exit 0
fi

URLS=(
  "https://ghfast.top/https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
  "https://mirror.ghproxy.com/https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
  "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
)

for url in "${URLS[@]}"; do
  echo "==> trying $url"
  if curl -fsSL --connect-timeout 30 --max-time 300 -o "$OUT" "$url" \
    && [[ "$(wc -c < "$OUT")" -gt 1000000 ]]; then
    echo "==> saved $OUT ($(wc -c < "$OUT") bytes)"
    exit 0
  fi
  rm -f "$OUT"
done

echo "ERROR: could not download en_core_web_sm wheel. Run from a machine with GitHub access," >&2
echo "       or copy the .whl manually to docker/vendor/" >&2
exit 1
