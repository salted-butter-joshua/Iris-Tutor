#!/usr/bin/env bash
# 在服务器上检查 HTTPS / Caddy 是否正常（排查 ERR_SSL_PROTOCOL_ERROR）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== docker compose ps (caddy) ==="
docker compose --profile https ps caddy 2>/dev/null || docker compose ps caddy

echo ""
echo "=== deploy/caddy/Caddyfile ==="
if [[ -f deploy/caddy/Caddyfile ]]; then
  cat deploy/caddy/Caddyfile
else
  echo "MISSING: run bash scripts/deploy.sh"
fi

echo ""
echo "=== .env (HTTPS related) ==="
grep -E '^(DEPLOY_HOST|HTTPS_|NEXT_PUBLIC_API_URL|TUTOR_CORS)' .env 2>/dev/null || true

echo ""
echo "=== curl https://127.0.0.1/ (first 20 lines) ==="
curl -vk --max-time 5 https://127.0.0.1/ 2>&1 | head -20 || echo "curl failed"

HOST="${DEPLOY_HOST:-your-host.example.com}"
echo ""
echo "=== curl https://${HOST}/ (first 20 lines) ==="
curl -vk --max-time 5 "https://${HOST}/" 2>&1 | head -20 || echo "curl failed"

echo ""
echo "=== curl http://${HOST}:3000/ (should be HTTP, not HTTPS) ==="
curl -sI --max-time 3 "http://${HOST}:3000/" | head -5 || echo "web:3000 unreachable"

echo ""
echo "=== caddy logs (last 25) ==="
docker compose --profile https logs caddy --tail 25 2>/dev/null || docker compose logs caddy --tail 25

echo ""
echo "Tips:"
echo "  - Use https://${HOST}  (NO :3000)"
echo "  - ERR_SSL_PROTOCOL_ERROR on :3000 means you used https://...:3000 — use http://...:3000 OR https://... without port"
echo "  - After Caddyfile change: docker compose --profile https up -d --force-recreate caddy"
