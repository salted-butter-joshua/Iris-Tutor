#!/usr/bin/env bash
# 去掉 .env 的 UTF-8 BOM 与 Windows CRLF（sync-deploy 从 Windows 上传时常见）
set -euo pipefail

ENV_FILE="${1:-.env}"
[[ -f "$ENV_FILE" ]] || exit 0

sed -i 's/\r$//' "$ENV_FILE"
# GNU sed: 去掉文件头 UTF-8 BOM
sed -i '1s/^\xEF\xBB\xBF//' "$ENV_FILE" 2>/dev/null || true
