# HTTPS 部署说明

浏览器麦克风、部分 Web API 要求 **HTTPS 或 localhost**。局域网用 `http://192.168.x.x` 时 Edge 会禁用麦克风；给站点配 HTTPS 后可正常授权。

本仓库用 **Caddy** 做反向代理，统一入口：

| 路径 | 后端 |
|------|------|
| `/` | Next.js `web:3000` |
| `/api/*` | FastAPI `api:8000` |
| `/iris-audio/*` | MinIO `minio:9000`（听力 mp3） |

---

## 方式一：局域网 IP（192.168.x.x）— 自签证书

适合你家/办公室服务器，**无需公网域名**。

### 一键部署（推荐）

Windows 本机：

```powershell
# deploy.env 里写好 DEPLOY_HOST；.env 里写好 MINIMAX_API_KEY
.\scripts\sync-deploy.ps1
```

或服务器上：

```bash
cd /home/joshua/english-teacher
bash scripts/deploy.sh
```

`deploy.sh` 会自动执行 `ensure-deploy-env.sh` → 生成 `deploy/caddy/Caddyfile` → 启动 **profile https** 下的 Caddy。

### 浏览器访问

打开 **`https://your-host.example.com`**（以 `deploy.env` / `.env` 里 `DEPLOY_HOST` 为准，**不要带 :3000**）。

首次会提示「连接不安全」—— 这是自签证书正常现象：

- 点 **高级 → 继续访问**；或
- 导出 Caddy 本地 CA 并安装到系统「受信任的根证书」：

```bash
bash scripts/export-caddy-ca.sh
# 生成 deploy/caddy/iris-local-ca.crt
```

Windows：双击 `deploy/caddy/iris-local-ca.crt` → 安装证书 → **本地计算机** → **受信任的根证书颁发机构**。

安装后 Edge 不再报警，麦克风可正常授权。

### 4. `.env` 关键项（`--write-env` 会自动写入）

```env
HTTPS_ENABLED=true
HTTPS_SITE_HOST=your-host.example.com
HTTPS_TLS_MODE=internal
NEXT_PUBLIC_API_URL=https://your-host.example.com
S3_PUBLIC_URL=https://your-host.example.com/iris-audio
TUTOR_CORS_ORIGINS=https://your-host.example.com
```

修改 `DEPLOY_HOST` 后重新 `bash scripts/deploy.sh`（会自动 rebuild web）。

---

## 方式二：公网域名 — Let's Encrypt 自动证书

适合有域名且服务器 **80/443 对公网开放**。

### 1. DNS

将 `iris.example.com` 的 A 记录指到服务器公网 IP。

### 2. 配置

```bash
# .env  excerpt
HTTPS_SITE_HOST=iris.example.com
HTTPS_TLS_MODE=auto
HTTPS_ACME_EMAIL=you@example.com
DEPLOY_HOST=iris.example.com

bash scripts/setup-https.sh --write-env
```

### 3. 启动

```bash
bash scripts/deploy.sh
```

访问 `https://iris.example.com`，证书由 Let's Encrypt 自动续期。

---

## 与 sync-deploy 配合

```powershell
.\scripts\sync-deploy.ps1
```

脚本会把 `deploy.env` 的 `DEPLOY_HOST` 写入 `.env`，远程 `deploy.sh` 自动配置 HTTPS 并启动 Caddy。

手动在服务器上：

```bash
bash scripts/deploy.sh
```

---

## 架构示意

```
浏览器  https://your-host.example.com
            │
            ▼
         Caddy :443
    ┌───────┼───────┐
    │       │       │
   web    api    minio
  :3000  :8000   :9000
```

HTTP `:80` 在 `internal` 模式下会自动跳转到 HTTPS。

---

## 常见问题

**Q: 配了 HTTPS 还要开 3000/8000 吗？**  
A: 可以只通过 443 访问。3000/8000/9000 仍默认映射，便于调试；生产可改 compose 去掉 `web`/`api` 的 `ports` 仅走 Caddy。

**Q: 听力 mp3 播不了？**  
A: 确认 `S3_PUBLIC_URL=https://你的主机/iris-audio`，且 Caddy 已代理 `/iris-audio/*`。

**Q: API 401 / CORS？**  
A: `TUTOR_CORS_ORIGINS` 必须与浏览器地址栏一致（含 `https://`）。

**Q: 自签证书每台设备都要点一次？**  
A: 在各设备运行 `bash scripts/export-caddy-ca.sh`（或从服务器拷出 `iris-local-ca.crt`）并安装到受信任根证书后，一次即可。
