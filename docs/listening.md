# 听力(Listening)接入说明

听力题 = LLM 出听力材料 + 四选一理解题 → TTS 合成音频 → 前端播放器作答。
判分确定性(和语法/阅读同理),错题进错题本走 SRS。难度↑ 时听力材料句子更长更复杂
(复用 `tutor/syntax_levels.py`)。

## 练习模式

| 模式 | 说明 |
|------|------|
| **一段一题** | 每段听力材料只跟一道理解题 |
| **一段多题** | 同一段材料连做 2–3 题 |
| **听写** | 听录音输入原文，词级 WER 评分 |
| **纯听精听** | 只听材料、无选择题，字幕随播放高亮 |

| 语料 | 说明 |
|------|------|
| **AI 生成** | LLM 即时出题 / 听写短句 |
| **公共语料库** | 内置 TED/BBC + 用户上传（`GET /api/listening/corpus`） |

### TED / 原声与字幕

内置语料见 `data/listening/builtin_corpus.json`：`external_url`、`subtitle_cues`、可选 `audio_url`。

用户上传：页面 `/practice/listening/corpus`，或 API `POST /api/listening/corpus` + `POST .../audio`（需 `TUTOR_AUDIO_DIR`）。

```json
{
  "n": 5,
  "skill": "listening",
  "listening_mode": "dictation",
  "listening_source": "corpus",
  "corpus_id": "ted-growth-mindset"
}
```

`listening_mode`: `single` | `set` | `dictation` | `passive`

## TTS 三层降级

```
1. MiniMax T2A(云,主)            ── 不可用 →
2. 本地 Kokoro 微服务(RTX 2080)   ── 不可用 →
3. 前端 Web Speech(浏览器朗读 transcript 兜底)
   ▲ 1/2 的产物按 hash(text+voice+speed) 存对象存储,生成过不重算
```

**关键**:三层任一缺失都不报错。什么都不配,听力也能用(走第 3 层,浏览器朗读),
接上云/本地后自动升级为高质量录音。`synthesize()` 永不抛错,不会拖垮出题。

## 开箱即用(零配置)
直接启动前后端即可:听力走浏览器 Web Speech 朗读,音质随设备,适合先跑通体验。

## 升级 1:云端 MiniMax T2A(推荐主力)
```bash
export MINIMAX_API_KEY=...          # 与对话同一个 key
export MINIMAX_GROUP_ID=...         # T2A 需要 GroupId(MiniMax 控制台获取)
export TUTOR_TTS_VOICE=English_expressive_narrator
# 需要对象存储落地(见下),否则无法产出 audio.url,仍回退浏览器朗读
```

## 升级 2:本地 Kokoro 降级(云挂了顶上,跑在 2080)
在 GPU 机器上单独装依赖并启动微服务:
```bash
pip install fastapi uvicorn kokoro soundfile numpy   # 不进主 requirements
python scripts/kokoro_server.py                       # 默认 :8500,首次自动下载 Kokoro-82M
```
主后端指向它:
```bash
export TUTOR_KOKORO_URL=http://<gpu-host>:8500/tts
export TUTOR_TTS_PROVIDER=auto       # auto=云优先,本地降级 / minimax / kokoro / none
```

## 对象存储(audio.url 落地)
云/本地 TTS 产出的 mp3 需要存下来给前端访问。二选一:

**A. S3 / MinIO(生产推荐)**
```bash
# 起一个本地 MinIO:
docker run -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=minio -e MINIO_ROOT_PASSWORD=minio123 \
  quay.io/minio/minio server /data --console-address ":9001"

export TUTOR_S3_ENDPOINT=http://127.0.0.1:9000
export TUTOR_S3_ACCESS_KEY=minio
export TUTOR_S3_SECRET_KEY=minio123
export TUTOR_S3_BUCKET=iris-audio
# 前端访问前缀(默认 endpoint/bucket);bucket 需可公开读或配置代理
export TUTOR_S3_PUBLIC_URL=http://127.0.0.1:9000/iris-audio
```

**B. 本地目录兜底(开发省事)**
```bash
export TUTOR_AUDIO_DIR=./media       # FastAPI 自动挂到 /media 提供访问
```

## 防剧透
听力题的 `transcript`(原文)**仅在降级无音频时**才下发给前端(供 Web Speech 朗读);
有录音时后端不下发 transcript,答案也从不下发,避免直接读到原文作弊。作答后在解析里展示。
