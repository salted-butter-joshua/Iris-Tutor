"""
配置 —— 模型 / DB / 人设 / SRS 参数。全部可被环境变量覆盖,默认开箱即用。
"""
from __future__ import annotations

import os


def _load_dotenv() -> None:
    """本机(非容器)运行时,从项目根 .env.local 读取配置。
    注意:只读 .env.local,不读 .env —— .env 是 docker compose 专用,里面是容器
    服务名地址(postgres/minio/kokoro),本机加载会连不上。本机用 .env.local(127.0.0.1)。
    用 setdefault:不覆盖已显式设置的环境变量(容器里 compose 注入的优先)。"""
    path = os.path.join(os.getcwd(), ".env.local")
    if not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_dotenv()

# ---- 模型(MiniMax 系列,走 OpenAI 兼容接口) ----
# 可选模型:MiniMax-M3 / MiniMax-M2.7 / MiniMax-M2.7-highspeed 等。
# highspeed 是同实力、更快更贵的变体(延迟换成本),benchmark 与标准版一致。
# 换模型只动这一行(或设 TUTOR_MODEL 环境变量)。
MODEL: str = os.environ.get("TUTOR_MODEL", "MiniMax-M2.7")
# 推理模型(M2.x)会先输出 <think> 思考再给 JSON,token 要给足,否则被截断导致解析失败。
MAX_TOKENS: int = int(os.environ.get("TUTOR_MAX_TOKENS", "8192"))

# MiniMax OpenAI 兼容 base_url:
#   全球:https://api.minimax.io/v1     国内:https://api.minimaxi.com/v1
# 用 TUTOR_BASE_URL 覆盖(切区域或换供应商时改这里)。
BASE_URL: str = os.environ.get("TUTOR_BASE_URL", "https://api.minimax.io/v1")

# API key:优先 MINIMAX_API_KEY,兼容 TUTOR_API_KEY;构造 LLM 时读取。
API_KEY: str | None = os.environ.get("MINIMAX_API_KEY") or os.environ.get("TUTOR_API_KEY")

# ---- 数据库 ----
# 本地开发默认 SQLite 文件；设置 DATABASE_URL 后自动切换 Postgres。
DB_PATH: str = os.environ.get("TUTOR_DB", os.path.join(os.getcwd(), "tutor.db"))
DATABASE_URL: str | None = os.environ.get("DATABASE_URL") or os.environ.get("TUTOR_DATABASE_URL")
# Postgres 连接池(并发上限)。Uvicorn 同步路由跑在线程池里,多并发请求共用 store。
DB_POOL_MIN: int = int(os.environ.get("TUTOR_DB_POOL_MIN", "1"))
DB_POOL_MAX: int = int(os.environ.get("TUTOR_DB_POOL_MAX", "10"))

# ---- 用户(v0 单人) ----
DEFAULT_USER: str = os.environ.get("TUTOR_USER", "me")

# ---- 学习目标 / 难度 ----
# 期望正确率(自适应难度的目标点;v0 未接,留给 AbilityModel)。
TARGET_P: float = float(os.environ.get("TUTOR_TARGET_P", "0.75"))

# ---- 写作 ----
# 写作是主观评分(is_correct=None),用 LLM 按 rubric 打 0–1 分。
# 能力(Elo)按"是否达标"更新:score ≥ WRITING_PASS 记作通过。
WRITING_PASS: float = float(os.environ.get("TUTOR_WRITING_PASS", "0.6"))
LISTENING_PASS: float = float(os.environ.get("TUTOR_LISTENING_PASS", "0.85"))

# ---- SRS(Leitner 盒子,单位:天) ----
# box1=立刻(0)、box2=1天、box3=3天、box4=7天、box5=16天。
BOX_DAYS: list[int] = [0, 1, 3, 7, 16]

# ---- 听力 TTS(三层降级:MiniMax 云 → 本地 Kokoro → 前端 Web Speech) ----
# provider 顺序:auto(云优先,本地降级) / minimax / kokoro / none。
TTS_PROVIDER: str = os.environ.get("TUTOR_TTS_PROVIDER", "auto")
TTS_VOICE: str = os.environ.get("TUTOR_TTS_VOICE", "English_expressive_narrator")
# MiniMax T2A:需要 GroupId(与 chat 用同一 API_KEY / BASE_URL)。
MINIMAX_GROUP_ID: str | None = os.environ.get("MINIMAX_GROUP_ID")
MINIMAX_TTS_MODEL: str = os.environ.get("TUTOR_TTS_MODEL", "speech-2.5-hd-preview")
# 本地 Kokoro 微服务地址(见 scripts/kokoro_server.py),如 http://127.0.0.1:8500/tts。
KOKORO_URL: str | None = os.environ.get("TUTOR_KOKORO_URL")

# ---- 音频对象存储(S3 / MinIO;否则本地目录兜底) ----
S3_ENDPOINT: str | None = os.environ.get("TUTOR_S3_ENDPOINT")  # MinIO 如 http://127.0.0.1:9000
S3_BUCKET: str = os.environ.get("TUTOR_S3_BUCKET", "iris-audio")
S3_ACCESS_KEY: str | None = os.environ.get("TUTOR_S3_ACCESS_KEY") or os.environ.get("AWS_ACCESS_KEY_ID")
S3_SECRET_KEY: str | None = os.environ.get("TUTOR_S3_SECRET_KEY") or os.environ.get("AWS_SECRET_ACCESS_KEY")
S3_REGION: str | None = os.environ.get("TUTOR_S3_REGION")
S3_PUBLIC_URL: str | None = os.environ.get("TUTOR_S3_PUBLIC_URL")  # 前端可访问的前缀,默认 endpoint/bucket
# 本地音频目录兜底(没配 S3 时);设了才启用,由 FastAPI /media 暴露。
AUDIO_DIR: str | None = os.environ.get("TUTOR_AUDIO_DIR")

# ---- 口语 STT(三层:Voicebox Whisper → 前端 Web Speech) ----
STT_PROVIDER: str = os.environ.get("TUTOR_STT_PROVIDER", "auto")
VOICEBOX_URL: str | None = os.environ.get("TUTOR_VOICEBOX_URL")  # 如 http://127.0.0.1:17493
WHISPER_URL: str | None = os.environ.get("TUTOR_WHISPER_URL")    # 如 http://whisper:8600

# ---- 发音评分(Echoic → 启发式 STT 对齐) ----
PRONUNCIATION_PROVIDER: str = os.environ.get("TUTOR_PRONUNCIATION_PROVIDER", "auto")
ECHOIC_URL: str | None = os.environ.get("TUTOR_ECHOIC_URL")      # 自托管 Echoic API 根地址

# 服务端是否持久化用户上传的原始音频(默认否,仅转写/评分)
SPEECH_STORE_AUDIO: bool = os.environ.get("TUTOR_SPEECH_STORE_AUDIO", "").lower() in ("1", "true", "yes")

# ---- 人设 ----
TEACHER_PERSONA: str = os.environ.get("TUTOR_PERSONA") or (
    "你是 Iris,一位耐心、鼓励、专业的英语老师,面向中文母语的 B1–B2 学习者。"
    "风格温暖、简洁,善用自然纠错(recast):先回应内容,再不着痕迹地把学生的错说法改对。"
    "讲解一律用中文,例句用英文。不啰嗦,不说教。"
)
