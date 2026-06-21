#!/usr/bin/env bash
# Ubuntu 首次部署：安装 Docker + Compose 插件（仅需执行一次）
set -euo pipefail

if command -v docker >/dev/null 2>&1; then
  echo "Docker 已安装: $(docker --version)"
else
  echo "==> 安装 Docker..."
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
  echo "已将当前用户加入 docker 组，请重新登录 SSH 后再执行 deploy.sh"
fi

if docker compose version >/dev/null 2>&1; then
  echo "Compose 已安装: $(docker compose version)"
else
  echo "==> 安装 Docker Compose 插件..."
  sudo apt-get update
  sudo apt-get install -y docker-compose-plugin
fi

echo ""
echo "首次环境准备完成。请确保:"
echo "  1. 重新登录 SSH（使 docker 组生效）"
echo "  2. 在项目目录执行: bash scripts/deploy.sh"
