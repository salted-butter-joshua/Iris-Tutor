#!/usr/bin/env bash
# 根据 .env 中的 DEPLOY_HOST 自动写入 HTTPS / Caddy / 前端 API 地址（默认开启 HTTPS）。
# deploy.sh 与 sync-deploy 在上传/部署前调用，无需手改 .env。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "ERROR: missing .env (need at least DEPLOY_HOST and MINIMAX_API_KEY)" >&2
  exit 1
fi

# shellcheck disable=SC1091
source .env

if [[ "${HTTPS_ENABLED:-true}" == "false" || "${HTTPS_ENABLED:-}" == "0" ]]; then
  echo "==> HTTPS_ENABLED=false, skip HTTPS env (use http://\${DEPLOY_HOST}:3000)"
  exit 0
fi

if [[ -z "${DEPLOY_HOST:-}" ]]; then
  echo "ERROR: DEPLOY_HOST must be set in .env (e.g. your-host.example.com)" >&2
  exit 1
fi

echo "==> Auto HTTPS for DEPLOY_HOST=${DEPLOY_HOST}"
bash scripts/setup-https.sh --write-env
