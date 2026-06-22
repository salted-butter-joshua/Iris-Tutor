# 部署与服务交互(听力本地 TTS + MinIO 存储)

整套栈用 docker compose 一键起:**postgres · redis · minio(+ 自动建桶) · kokoro(本地 TTS) · api · web**。

## 服务交互图(关键:容器内用服务名,浏览器用宿主 IP)

```
浏览器 ──(宿主IP:3000)──► web(Next.js)
浏览器 ──(宿主IP:8000)──► api(FastAPI)
浏览器 ──(宿主IP:9000)──► minio   ← 直接拉听力 mp3(桶设了匿名可读)

api ──(minio:9000)────► minio    ← 后端存 mp3(boto3,容器内服务名)
api ──(kokoro:8500)───► kokoro   ← 听力语音合成(本地 Kokoro-82M)
api ──(postgres:5432)─► postgres
api ──(redis:6379)────► redis
```

- 后端存音频用 `TUTOR_S3_ENDPOINT=http://minio:9000`(容器网络内)。
- 给前端的音频地址用 `S3_PUBLIC_URL=http://<宿主IP>:9000/iris-audio`(浏览器能访问)。
  这两个分开,正是 `tutor/tts/storage.py` 里 endpoint 与 public_url 的设计。

## 一键启动(部署机上)

```bash
# 1) 确认 .env 里这几项正确:
#    DEPLOY_HOST / NEXT_PUBLIC_API_URL  = 宿主局域网 IP
#    S3_PUBLIC_URL = http://<宿主IP>:9000/iris-audio
#    MINIO_ROOT_USER / MINIO_ROOT_PASSWORD = 你的 MinIO 账号

# 2) 构建并起全栈(api 会装 boto3/httpx;kokoro 首次构建会下载 Kokoro-82M 权重)
docker compose up -d --build

# 3) 看日志确认 minio-init 建桶成功、kokoro 起来
docker compose logs -f minio-init kokoro
```
`minio-init` 打印 `minio bucket ready` 即表示桶已建好且设为匿名可读。

## 验证音频链路是否打通

```bash
# a) api 容器内自检:TTS 是否就绪(应为 True / ['kokoro'] / S3Storage)
docker compose exec api python -c "from tutor.api.deps import get_tts; t=get_tts(); print('enabled=',t.enabled(),'providers=',[p.name for p in t.providers],'storage=',type(t.storage).__name__ if t.storage else None)"

# b) 直接测本地 Kokoro 合成(应返回 audio/mpeg)
curl -s -o /tmp/a.mp3 -X POST http://localhost:8500/tts -H "Content-Type: application/json" -d '{"text":"Hello, this is a listening test.","voice":"af_heart","speed":1.0}' && file /tmp/a.mp3

# c) 浏览器做一道听力题,F12 → Network 应看到对 <宿主IP>:9000 的 .mp3 请求并 200
```

## 用 RTX 2080 加速 Kokoro(可选)
1. 宿主装 nvidia-container-toolkit。
2. [docker-compose.yml](../docker-compose.yml) 的 `kokoro` 服务取消 GPU `deploy` 注释。
3. [Dockerfile.kokoro](../Dockerfile.kokoro) 把 torch 换成 CUDA 版(`--index-url .../cu121`)。
4. `docker compose up -d --build kokoro`。
CPU 版也能用(82M 模型合成几句话约 1-3 秒),GPU 主要降延迟。

## 降级关系(任一层挂掉都不影响出题)
Kokoro 不可用 → 前端 Web Speech 朗读;MinIO 不可用 → 无 audio.url,同样回退浏览器朗读。
听力功能永不因 TTS/存储故障而出不了题。

## 本机(非容器)调试
`.env` 是容器专用(地址是服务名 postgres/minio/kokoro),**本机不要用它**,
否则会去连不存在的 `postgres` 主机。本机改建项目根 `.env.local`(已 gitignore),
用 `127.0.0.1` 地址,后端启动时自动读取。例如:

```
# 留空/不设 DATABASE_URL 则用 SQLite
TUTOR_TTS_PROVIDER=kokoro
TUTOR_KOKORO_URL=http://127.0.0.1:8500/tts
TUTOR_S3_ENDPOINT=http://127.0.0.1:9000
TUTOR_S3_ACCESS_KEY=minioadmin
TUTOR_S3_SECRET_KEY=minioadmin123
TUTOR_S3_BUCKET=iris-audio
TUTOR_S3_PUBLIC_URL=http://127.0.0.1:9000/iris-audio
```
再 `pip install -r requirements.txt`(含 boto3)、`python scripts/kokoro_server.py` 起本地 Kokoro。

## 口语 STT / 发音评分(可选)

与 TTS 对称,支持三层降级:

| 层级 | 环境变量 | 说明 |
|------|----------|------|
| Voicebox | `TUTOR_VOICEBOX_URL=http://127.0.0.1:17493` | 本地 [Voicebox](https://github.com/jamiepine/voicebox) Whisper STT |
| Whisper 微服务 | `TUTOR_WHISPER_URL=http://127.0.0.1:8600` | `python scripts/whisper_server.py` |
| 浏览器 | (默认) | Web Speech API,无需服务端 |

发音评分:

| 层级 | 环境变量 | 说明 |
|------|----------|------|
| Echoic | `TUTOR_ECHOIC_URL=http://127.0.0.1:8787` | 自托管 [Echoic](https://github.com/xialeistudio/echoic) |
| 启发式 | (Echoic 未配置时) | STT 转写 vs 参考句词级对齐 |

STT/评分结果缓存在 `speech_cache` 表(与 `word_cache` 类似)。
