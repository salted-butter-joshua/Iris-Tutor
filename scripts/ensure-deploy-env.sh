#!/usr/bin/env bash
# 部署前自动补齐 .env（HTTPS 默认开，仅需 DEPLOY_HOST）。
# 由 deploy.sh / sync-deploy 调用，无需手改 HTTPS 相关项。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

ENV_FILE="$ROOT/.env"

if [[ -f "$ENV_FILE" ]]; then
  bash "$ROOT/scripts/normalize-env.sh" "$ENV_FILE"
fi

upsert_env() {
  local key="$1" val="$2"
  if [[ ! -f "$ENV_FILE" ]]; then
    echo "${key}=${val}" >> "$ENV_FILE"
    return
  fi
  if grep -q "^${key}=" "$ENV_FILE" 2>/dev/null; then
    sed -i "s|^${key}=.*|${key}=${val}|" "$ENV_FILE"
  else
    echo "${key}=${val}" >> "$ENV_FILE"
  fi
}

if [[ ! -f "$ENV_FILE" ]]; then
  cat > "$ENV_FILE" <<'EOF'
# 由 scripts/ensure-deploy-env.sh 生成；请填写 MINIMAX_API_KEY
MINIMAX_API_KEY=
EOF
fi

# shellcheck disable=SC1091
source "$ENV_FILE"

HOST="${DEPLOY_HOST:-}"
if [[ -z "$HOST" ]]; then
  echo "ERROR: .env 缺少 DEPLOY_HOST（与 deploy.env 中一致，如 your-host.example.com）" >&2
  exit 1
fi

# HTTPS 默认开启；仅 HTTPS_ENABLED=false 时关闭
if [[ "${HTTPS_ENABLED:-true}" == "false" || "${HTTPS_ENABLED:-true}" == "0" ]]; then
  upsert_env HTTPS_ENABLED false
  echo "==> HTTPS disabled (HTTPS_ENABLED=false)"
  exit 0
fi

upsert_env DEPLOY_HOST "$HOST"
upsert_env HTTPS_ENABLED true
upsert_env HTTPS_SITE_HOST "${HTTPS_SITE_HOST:-$HOST}"

if [[ -z "${HTTPS_TLS_MODE:-}" ]]; then
  if [[ "$HOST" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || [[ "$HOST" == *:* ]]; then
    upsert_env HTTPS_TLS_MODE internal
  else
    upsert_env HTTPS_TLS_MODE auto
  fi
fi

bash "$ROOT/scripts/setup-https.sh" --write-env
echo "==> .env ready for HTTPS deploy (host=$HOST)"
