#!/usr/bin/env bash
# 为局域网 HTTPS 生成自签证书（含 127.0.0.1 + DEPLOY_HOST SAN）
# 避免 Caddy「tls internal」对 IP 访问时的 TLS internal error。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

CERT_DIR="$ROOT/deploy/caddy/certs"
mkdir -p "$CERT_DIR"

if [[ ! -f .env ]]; then
  echo "ERROR: missing .env" >&2
  exit 1
fi

bash "$ROOT/scripts/normalize-env.sh" .env
# shellcheck disable=SC1091
source .env

HOST="${HTTPS_SITE_HOST:-${DEPLOY_HOST:-}}"
if [[ -z "$HOST" ]]; then
  echo "ERROR: DEPLOY_HOST not set" >&2
  exit 1
fi

META="$CERT_DIR/.meta"
NEED=1
if [[ -f "$CERT_DIR/cert.pem" && -f "$CERT_DIR/key.pem" && -f "$META" ]]; then
  if grep -q "^host=${HOST}$" "$META" 2>/dev/null; then
    NEED=0
  fi
fi

if [[ "$NEED" -eq 0 ]]; then
  echo "==> TLS certs already exist for host=$HOST"
  exit 0
fi

SAN="DNS:localhost,IP:127.0.0.1"
if [[ "$HOST" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  SAN="${SAN},IP:${HOST}"
else
  SAN="${SAN},DNS:${HOST}"
fi

echo "==> Generating self-signed cert (SAN: $SAN)"
openssl req -x509 -nodes -days 825 -newkey rsa:2048 \
  -keyout "$CERT_DIR/key.pem" \
  -out "$CERT_DIR/cert.pem" \
  -subj "/CN=${HOST}" \
  -addext "subjectAltName=${SAN}"

echo "host=${HOST}" > "$META"
echo "==> wrote $CERT_DIR/cert.pem and key.pem"
