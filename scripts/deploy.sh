#!/usr/bin/env bash
# Ubuntu 上一键构建并启动（在已同步代码的目录内执行）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "缺少 .env，请先: cp .env.example .env 并填写 DEPLOY_HOST / MINIMAX_API_KEY 等"
  exit 1
fi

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

echo "==> 构建 kokoro(听力 TTS,已优化国内源)..."
docker compose --env-file .env build kokoro

echo "==> 构建 api..."
docker compose --env-file .env build api

echo "==> 构建 web..."
docker compose --env-file .env build web

echo "==> 启动全栈..."
docker compose --env-file .env up -d

echo ""
echo "==> 等待 kokoro 就绪(首次启动需下载 Kokoro-82M,约 3-10 分钟)..."
ready=0
for i in $(seq 1 40); do
  if docker compose exec -T kokoro python -c \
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
  echo "WARN: kokoro 尚未 ready,请查看: docker compose logs kokoro --tail 50"
fi

echo ""
echo "==> TTS 冒烟测试..."
if docker compose exec -T api python -c "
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
docker compose ps

HOST="${DEPLOY_HOST:-localhost}"
echo ""
echo "完成:"
echo "  前端  http://${HOST}:${WEB_PORT:-3000}"
echo "  API   http://${HOST}:${API_PORT:-8000}/docs"
echo "  健康  http://${HOST}:${API_PORT:-8000}/api/health"
echo "  Kokoro http://${HOST}:${KOKORO_PORT:-8500}/health"
