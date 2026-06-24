#!/usr/bin/env bash
# 导出自签证书供 Windows / 手机安装信任（局域网 HTTPS）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OUT="$ROOT/deploy/caddy/iris-local-ca.crt"
CERT="$ROOT/deploy/caddy/certs/cert.pem"

if [[ -f "$CERT" ]]; then
  cp "$CERT" "$OUT"
  echo "已导出: $OUT (from deploy/caddy/certs/cert.pem)"
elif docker compose --profile https ps caddy 2>/dev/null | grep -q Up; then
  docker compose --profile https exec -T caddy \
    cat /etc/caddy/certs/cert.pem > "$OUT"
  echo "已导出: $OUT (from caddy container)"
else
  echo "ERROR: 无证书。先 bash scripts/deploy.sh 或 bash scripts/gen-caddy-certs.sh" >&2
  exit 1
fi

echo ""
echo "Windows 信任步骤:"
echo "  1. 将 $OUT 拷到本机"
echo "  2. 双击 → 安装证书 → 本地计算机 → 受信任的根证书颁发机构"
echo "  3. 重启 Edge，访问 https://<DEPLOY_HOST>"
