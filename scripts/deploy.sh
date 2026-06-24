#!/usr/bin/env bash
# Ubuntu 上一键构建并启动（在已同步代码的目录内执行）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "缺少 .env — 若用 sync-deploy，请在本机配置 deploy.env + MINIMAX_API_KEY（见 .env.example）"
  exit 1
fi

bash scripts/normalize-env.sh .env

# 自动写入 HTTPS / NEXT_PUBLIC_API_URL 等（默认开启 HTTPS）
bash scripts/ensure-deploy-env.sh

# shellcheck disable=SC1091
source .env

if [[ -z "${MINIMAX_API_KEY:-}" ]]; then
  echo "警告: MINIMAX_API_KEY 未设置，练习/对话接口将不可用"
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker not in PATH. Run: bash scripts/ubuntu-setup.sh" >&2
  exit 1
fi

export DOCKER_BUILDKIT=1

USE_HTTPS=1
if [[ "${HTTPS_ENABLED:-true}" == "false" || "${HTTPS_ENABLED:-true}" == "0" ]]; then
  USE_HTTPS=0
fi

COMPOSE_FILES=(-f docker-compose.yml)
compose() { docker compose "${COMPOSE_FILES[@]}" "$@"; }

if [[ "$USE_HTTPS" -eq 1 ]]; then
  if [[ ! -f deploy/caddy/Caddyfile ]]; then
    echo "ERROR: missing deploy/caddy/Caddyfile after ensure-deploy-env" >&2
    exit 1
  fi
  if [[ ! -f deploy/caddy/certs/cert.pem ]]; then
    echo "ERROR: missing deploy/caddy/certs — run setup-https again" >&2
    exit 1
  fi
  export COMPOSE_PROFILES=https
  echo "==> HTTPS: Caddy on :80 / :443 (OpenSSL cert)"
else
  unset COMPOSE_PROFILES
fi

echo "==> Docker registry check (fix dead Tsinghua mirror if needed)..."
bash scripts/fix-docker-registry.sh

WHEEL="docker/vendor/en_core_web_sm-3.8.0-py3-none-any.whl"
if [[ ! -f "$WHEEL" ]] || [[ $(wc -c < "$WHEEL") -lt 1000000 ]]; then
  echo "==> Missing spacy wheel for kokoro; fetching..."
  bash scripts/fetch-spacy-wheel.sh
fi

echo "==> 构建 kokoro(听力 TTS,已优化国内源)..."
compose build kokoro

echo "==> 构建 api..."
compose build api

echo "==> 构建 web..."
compose build web

echo "==> 启动全栈..."
compose up -d
if [[ "$USE_HTTPS" -eq 1 ]]; then
  echo "==> 重载 Caddy（应用最新 Caddyfile）..."
  compose up -d --force-recreate caddy
fi

echo ""
echo "==> 等待 kokoro 就绪(首次启动需下载 Kokoro-82M,约 3-10 分钟)..."
ready=0
for i in $(seq 1 40); do
  if compose exec -T kokoro python -c \
    "import json,urllib.request; r=json.load(urllib.request.urlopen('http://127.0.0.1:8500/health', timeout=5)); exit(0 if r.get('ready') else 1)" \
    2>/dev/null; then
    ready=1
    echo "kokoro 已就绪"
    break
  fi
  echo "  等待中... (${i}/40)"
  sleep 15
done
if [[ "$ready" -ne 1 ]]; then
  echo "WARN: kokoro 尚未 ready,请查看: compose logs kokoro --tail 50"
fi

echo ""
echo "==> TTS 冒烟测试..."
if compose exec -T api python -c "
from tutor.api.deps import get_tts
t = get_tts()
ref = t.synthesize('Hello, this is a listening test.')
print('enabled=', t.enabled(), 'voice=', t.voice, 'result=', ref)
assert ref is not None, 'synthesize returned None'
"; then
  echo "TTS 链路 OK"
else
  echo "WARN: TTS 冒烟失败,请检查 kokoro / minio 日志"
fi

echo ""
echo "==> 服务状态"
compose ps

HOST="${DEPLOY_HOST:-localhost}"
HTTPS_HOST="${HTTPS_SITE_HOST:-$HOST}"
if [[ "$USE_HTTPS" -eq 1 ]]; then
  WEB_URL="https://${HTTPS_HOST}"
  API_URL="https://${HTTPS_HOST}/api"
else
  WEB_URL="http://${HOST}:${WEB_PORT:-3000}"
  API_URL="http://${HOST}:${API_PORT:-8000}"
fi

echo ""
echo "完成:"
echo "  前端  ${WEB_URL}"
echo "  API   ${API_URL}/docs"
echo "  健康  ${API_URL}/health"
if [[ "$USE_HTTPS" -eq 1 ]]; then
  echo "  自签证书: 浏览器首次需「高级 → 继续」; 可选 bash scripts/export-caddy-ca.sh"
else
  echo "  Kokoro http://${HOST}:${KOKORO_PORT:-8500}/health"
fi
