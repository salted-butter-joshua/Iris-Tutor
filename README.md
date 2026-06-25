<div align="center">

<img src="docs/assets/screenshots/hub.png" alt="Iris Tutor Hub" width="820"/>

<h1>Iris Tutor</h1>

<p>
  <strong>一个自适应英语老师，把 LLM 关在出题与对话里，把判分与节奏交给确定性代码。</strong>
</p>
<p>
  <sub>An adaptive English tutor that keeps LLMs to generation &amp; dialogue, and leaves grading &amp; pacing to deterministic code.</sub>
</p>

<p>
  <a href="#-快速开始"><img src="https://img.shields.io/badge/setup-2_min-22c55e" alt="setup"></a>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Node-18+-339933?logo=node.js&logoColor=white" alt="Node"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Next.js-14-000?logo=next.js&logoColor=white" alt="Next.js"/>
  <img src="https://img.shields.io/badge/LangGraph-编排-6366F1" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Postgres-pgvector-336791?logo=postgresql&logoColor=white" alt="Postgres"/>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"/>
</p>

<p>
  <a href="#-功能一览">功能</a> ·
  <a href="#-架构">架构</a> ·
  <a href="#-技术栈">技术栈</a> ·
  <a href="#-快速开始">快速开始</a> ·
  <a href="#-界面预览">界面</a> ·
  <a href="#-cursor-agent-skills产品迭代工作链">Skills</a> ·
  <a href="#-路线图">路线图</a>
</p>

</div>

---

## ✨ 为什么是 Iris

绝大多数 AI 学习应用把整条链路丢给 LLM —— 学习记录、判分、复习节奏全靠模型一句话。**结果是不可复现、不可审计、随模型更新而漂移。**

Iris 走另一条路:

- 🧠 **能力模型 (Elo)、间隔复习 (Leitner)、自适应路由都是普通代码**，可复现、可审计、可重放。
- 🤖 **LLM 只负责生成与对话** —— 出题、自然纠错、写作 rubric 评分。所有 I/O 通过 `tutor/contracts.py` 的 Pydantic 契约。
- 🔌 **Provider 抽象**: 换模型 (MiniMax / Anthropic / OpenAI) 不动业务代码；换 TTS (Kokoro / MiniMax / ElevenLabs)、换 STT (Whisper / Voicebox / Echoic) 同理。
- 📊 **`attempts` 表只追加 = 真相之源**。能力值、错题本、SRS 状态都是它的派生视图，随时可重算。

> 个人开源项目 · 从 CLI MVP 演进到 Web 全栈 · 设计文档与迭代记录在 [`docs/`](docs/)

---

## 🚀 功能一览

<table>
<tr>
<td width="50%" valign="top">

### 四技能 + 口语 + 发音

- **听** 单题 / 题组 / 听写 / 泛听；内置 TED 语料 + 自定义上传；Kokoro 人声、慢速、字幕
- **说** 场景口语练习 + 与 Iris 自由对话，自然纠错 (recast)
- **读** 篇章理解 + 关键词追问
- **写** 自由写作 + LLM rubric 评分 + 词级修改建议
- **语法** 选择题精练，难度跟句法梯度走 (B1 → C1+)
- **发音实验室** 跟读评分，词级 OK / 多读 / 漏读高亮

</td>
<td width="50%" valign="top">

### 发现 · 词汇 · 自适应闭环

- **Discover** 周榜推荐、难度筛选、分页刷新；无数据时不占位展示
- **公共词库** 四级 / 六级 / 考研 / NGSL / AWL 等成套导入；生词本 + 间隔复习
- **Elo 能力模型** 每答一题都在调整难度
- **Leitner 间隔复习** 错题进盒、记得升、忘了归零
- **题库检索** 按 Skill / 概念 / 关键词翻历史题
- **学习统计** 累计、正确率、多技能能力雷达
- **设置中心** 麦克风诊断、隐私与转述偏好

</td>
</tr>
</table>

**学习闭环 — 始终一致**:

```
plan → generate → grade → feedback → SRS schedule → attempts(append-only)
       (LLM)      (代码)              (代码)         (代码)
```

---

## 🏗 架构

```mermaid
flowchart TB
    classDef ui fill:#EFF6FF,stroke:#3B82F6,color:#1E3A8A
    classDef api fill:#FAF5FF,stroke:#8B5CF6,color:#5B21B6
    classDef llm fill:#FEF3C7,stroke:#F59E0B,color:#92400E
    classDef speech fill:#ECFDF5,stroke:#10B981,color:#065F46
    classDef store fill:#F1F5F9,stroke:#64748B,color:#1E293B

    User(["👤 学习者<br/>Browser"]):::ui

    subgraph Frontend["Next.js 14 · App Router · Tailwind"]
        direction TB
        subgraph Pages["主要页面"]
            direction LR
            Hub["练习 Hub<br/>语法·听·说·读·写·发音"]:::ui
            Discover["发现<br/>周榜·筛选"]:::ui
            VocabUI["词汇<br/>公共词库·生词本"]:::ui
            Library["题库检索"]:::ui
            ReviewUI["错题复习"]:::ui
            ChatUI["对话"]:::ui
            StatsUI["统计"]:::ui
        end
        subgraph Client["客户端能力"]
            direction LR
            Player["AudioPlayer<br/>Kokoro / Web Speech"]:::ui
            Mic["MediaRecorder<br/>口语·听写·发音"]:::ui
        end
    end

    subgraph API["FastAPI · 业务编排"]
        direction TB
        Routes["REST API<br/>auth · practice · discover · vocabulary<br/>items · review · chat · speech · listening · stats"]:::api
        Graph["LangGraph 状态机<br/>plan → generate → grade"]:::api
        Engine["engine.py<br/>Elo · Leitner SRS · attempts"]:::api
        Plugins["ActivityPlugin<br/>Grammar · Reading · Listening · Writing"]:::api
        Discovery["discovery/<br/>周榜·内置候选·投票"]:::api
        VocabSvc["vocab/<br/>查词·词库·间隔复习"]:::api
        Teacher["teacher.py<br/>对话纠错 recast"]:::api
    end

    subgraph LLMLayer["LLM"]
        Provider["LLMClient 抽象"]:::llm
        MiniMax["MiniMax M2.7<br/>OpenAI-compatible"]:::llm
    end

    subgraph SpeechLayer["语音"]
        TTS["Kokoro 82M · TTS"]:::speech
        STT["faster-whisper · STT"]:::speech
        Pron["发音评分<br/>Heuristic / Echoic"]:::speech
    end

    subgraph Data["数据与对象存储"]
        PG[("Postgres / SQLite<br/>+ pgvector")]:::store
        Redis[("Redis 7")]:::store
        MinIO[("MinIO / 本地 media<br/>音频对象")]:::store
        Decks[("内置 data/<br/>词库·Discover 语料")]:::store
    end

    User -->|HTTPS| Frontend
    Frontend <-->|REST · JWT| Routes
    Routes --> Graph
    Graph --> Plugins --> Engine
    Routes --> Discovery
    Routes --> VocabSvc
    Routes --> Teacher
    Routes --> STT
    Routes --> Pron
    Plugins --> Provider --> MiniMax
    Teacher --> Provider
    Plugins --> TTS
    Routes --> TTS
    Pron --> STT
    Engine --> PG
    Engine --> Redis
    Discovery --> PG
    VocabSvc --> PG
    VocabSvc --> Decks
    TTS --> MinIO
    User -.->|播放音频| MinIO
```

**几条贯穿全栈的设计铁律:**

1. **判分 / SRS / 路由 = 代码**。LLM 只输出生成内容，所有数值由代码算。
2. **契约优先**。`Pydantic + OpenAPI` 是前后端唯一的语言。
3. **`attempts` 仅追加** —— 它是真相之源，其余皆派生。
4. **接缝抽象**。LLM / TTS / STT / Storage 全是 Protocol 后面的替身。

---

## 🧰 技术栈

| 前端 | 后端 | AI / 语音 | 数据 | DevOps |
|------|------|-----------|------|--------|
| **Next.js 14** (App Router) | **FastAPI** + async | **MiniMax M2.7** (OpenAI 兼容) | **Postgres 16** + pgvector | **Docker Compose** (8 服务) |
| **React 18 + TypeScript** | **LangGraph** 状态机 | **Kokoro 82M** 本地 TTS | **Redis 7** (缓存/会话) | **Caddy** (HTTPS · 自动证书) |
| **Tailwind CSS** | **Pydantic v2** 契约 | **faster-whisper** 本地 STT | **MinIO** (S3 兼容音频存储) | **psycopg-pool** (并发安全) |
| **lucide-react** 图标 | **psycopg 3** + 连接池 | **lameenc** mp3 编码 | **SQLite** (零依赖开发) | **国内镜像源** Dockerfile |
| **Playwright** 截图脚本 | **bcrypt + JWT** 认证 | 可选 Echoic 声学评分 | (pgvector 留 V3 语义检索) | 可选 GPU (nvidia-toolkit) |

---

## ⚡ 快速开始

### 选项 A — Docker 一键起全栈 (推荐)

```bash
git clone https://github.com/<your-handle>/iris-tutor.git
cd iris-tutor

cp .env.example .env          # 填 MINIMAX_API_KEY 和 TUTOR_JWT_SECRET
docker compose up -d --build
```

启动后:

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端 | http://localhost:3000 | Next.js 应用 |
| API | http://localhost:8000/docs | Swagger 自动文档 |
| MinIO 控制台 | http://localhost:9001 | 音频对象管理 |
| Kokoro TTS | :8500 | 听力合成 |
| Whisper STT | :8600 | 发音 / 口语转写 |

听力题首次出题会触发 Kokoro 下载模型(约 1 分钟),之后所有合成都是秒级 + MinIO 缓存。

### 选项 B — 本地开发 (无 Docker)

```bash
# 后端
pip install -r requirements.txt
python smoke_test.py          # 离线全链路自检(不需要 API key)
uvicorn tutor.api.main:app --reload --port 8000

# 前端
cd web && npm install && npm run dev
```

API 文档: http://localhost:8000/docs · 前端: http://localhost:3000

### 麦克风与 HTTPS（口语 / 发音 / 听写）

浏览器规定：**麦克风**（`getUserMedia`）只能在**安全上下文**里用，即 **`https://`** 或 **`http://localhost` / `127.0.0.1`**。

| 访问地址 | 麦克风 | 说明 |
|----------|--------|------|
| `https://你的域名或IP` | ✅ | 局域网 / 公网部署推荐，见 [`docs/https.md`](docs/https.md) |
| `http://localhost:3000` | ✅ | 本机 `npm run dev` 开发 |
| `http://192.168.x.x:3000` | ❌ | Edge / Chrome 会禁用麦克风，页面会提示「需 HTTPS」 |

**受影响的模块**：口语练习、发音实验室、听力听写（需录音）、设置页麦克风诊断。  
**不强制 HTTPS 的模块**：语法 / 阅读 / 写作、Discover、词汇、题库、复习、**文字对话**（`/chat` 纯打字）、听力播放（TTS 放音一般可用）。

若在局域网用 Docker 访问，请走 **Caddy 443**（`scripts/deploy.sh` 会自动配 HTTPS），不要直接用 `http://IP:3000` 练口语。自签证书首次需在浏览器点「继续访问」，或安装 `deploy/caddy/iris-local-ca.crt`。

### 选项 C — 命令行 (CLI 调试)

```bash
export MINIMAX_API_KEY=...
python -m tutor.cli practice --n 5
python -m tutor.cli review
python -m tutor.cli chat
```

更多部署细节: [`docs/deploy.md`](docs/deploy.md) · HTTPS: [`docs/https.md`](docs/https.md) · 听力 TTS: [`docs/listening.md`](docs/listening.md)

---

## 🎨 界面预览

<table>
<tr>
<td><img src="docs/assets/screenshots/practice-grammar.png" alt="语法练习" width="410"/></td>
<td><img src="docs/assets/screenshots/practice-listening.png" alt="听力" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>语法</b> · 选择题 + 即时解析</sub></td>
<td align="center"><sub><b>听力</b> · 语料库 · 单题 / 题组 / 听写 / 泛听</sub></td>
</tr>
<tr>
<td><img src="docs/assets/screenshots/practice-reading.png" alt="阅读" width="410"/></td>
<td><img src="docs/assets/screenshots/practice-writing.png" alt="写作" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>阅读</b> · 篇章理解 + 词义追问</sub></td>
<td align="center"><sub><b>写作</b> · rubric 评分 + 词级修改建议</sub></td>
</tr>
<tr>
<td><img src="docs/assets/screenshots/practice-speaking.png" alt="口语" width="410"/></td>
<td><img src="docs/assets/screenshots/practice-pronunciation.png" alt="发音" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>口语</b> · 场景对话 · 语音识别</sub></td>
<td align="center"><sub><b>发音</b> · 跟读评分 · 词级对齐高亮</sub></td>
</tr>
<tr>
<td><img src="docs/assets/screenshots/discover.png" alt="发现" width="410"/></td>
<td><img src="docs/assets/screenshots/vocabulary.png" alt="词汇" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>发现</b> · 周榜推荐 · 难度筛选 · 分页</sub></td>
<td align="center"><sub><b>词汇</b> · 公共词库导入 · 生词本 · 复习</sub></td>
</tr>
<tr>
<td><img src="docs/assets/screenshots/library.png" alt="题库" width="410"/></td>
<td><img src="docs/assets/screenshots/review.png" alt="复习" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>题库</b> · 按 Skill / 概念 / 关键词检索</sub></td>
<td align="center"><sub><b>复习</b> · Leitner 间隔 · 错题回炉</sub></td>
</tr>
<tr>
<td><img src="docs/assets/screenshots/chat.png" alt="对话" width="410"/></td>
<td><img src="docs/assets/screenshots/stats.png" alt="统计" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>对话</b> · 与 Iris 自由聊天 · 自然纠错</sub></td>
<td align="center"><sub><b>统计</b> · 多技能能力 + 正确率趋势</sub></td>
</tr>
</table>

<details>
<summary>查看更多 · 登录 / 设置</summary>

<table>
<tr>
<td><img src="docs/assets/screenshots/login.png" alt="登录" width="410"/></td>
<td><img src="docs/assets/screenshots/settings.png" alt="设置" width="410"/></td>
</tr>
<tr>
<td align="center"><sub><b>登录 / 注册</b> · 单账号即开即用</sub></td>
<td align="center"><sub><b>设置</b> · 转述开关 · 麦克风权限诊断</sub></td>
</tr>
</table>

</details>

---

## 📁 项目结构

```
iris-tutor/
├── tutor/                  # Python 后端
│   ├── api/                # FastAPI 路由 · 依赖注入 · Pydantic schemas
│   ├── graph/              # LangGraph 练习状态机
│   ├── plugins/            # 题型插件 (grammar/reading/listening/writing)
│   ├── speech/             # STT / 发音评分编排
│   ├── tts/                # TTS provider 抽象 + MinIO 落地
│   ├── vocab/              # 生词本服务
│   ├── contracts.py        # 跨组件契约 (Pydantic)
│   ├── interfaces.py       # Protocol 接缝定义
│   ├── ability.py          # Elo 能力模型
│   ├── scheduler.py        # Leitner SRS
│   ├── syntax_levels.py    # 难度 → 句法梯度映射
│   ├── engine.py           # 学习闭环编排
│   └── store_pg.py         # Postgres 实现 (连接池)
├── web/                    # Next.js 前端
│   ├── src/app/            # App Router 页面
│   ├── src/components/     # AudioPlayer / QuestionCard / FeedbackPanel ...
│   └── src/lib/            # api 客户端 / speech / userPrefs
├── scripts/                # kokoro_server / whisper_server / 部署脚本
├── deploy/caddy/           # Caddyfile + 自签证书
├── docs/                   # 需求 · 架构 · 迭代 · 评审记录
├── docker-compose.yml      # 8 服务编排
├── Dockerfile{,.kokoro,.whisper}
└── smoke_test.py           # 无需 key 的全链路自检
```

---

## 🧪 验证

```bash
python smoke_test.py                  # 后端核心(无网络)
python api_smoke_test.py              # FastAPI 端到端 (mock LLM)
cd web && npx tsc --noEmit            # 前端类型检查
cd web && npm run screenshots         # 重生成 docs/assets/screenshots/
```

---

## 🗺 路线图

| 阶段 | 状态 | 重点 |
|------|------|------|
| **V0** CLI 闭环 | ✅ | 出题 / 判分 / SRS / 对话 |
| **V1** Web 骨架 | ✅ | FastAPI + Next.js + 多用户 + Elo |
| **V2** 四技能 + 检索 | ✅ | Hub / 阅读 / 听力 / 写作 / 题库 |
| **V2.1** 口语 + 发音 | ✅ | Kokoro / Whisper / 启发式发音评分 |
| **V3** 听写 + 真人语料 | 🚧 | Common Voice + LibriSpeech ingestion · 见 [`docs/iterations/`](docs/iterations/) |
| **V3.1** 声学评分 | 📋 | 可选 Echoic · Goodness-of-Pronunciation |
| **V4** 规模化 | 📋 | RAG 教材 · DSPy prompt 优化 · 移动端 |

---

## 🔗 Cursor Agent Skills（产品迭代工作链）

本仓库在 [`.cursor/skills/`](.cursor/skills/) 提供一组 **Iris 前缀** 的 Cursor Agent Skill，用于把「用户反馈 → 技术评审 → 升级规格 → UI 设计 → 人工批准 → 开发」串成可追溯文档链。**默认只产出文档，不自动改代码**；实施需在 `ITER-*` 评审包批准后，按 `UPG-*` / `DES-*` 分任务执行。

**注意：不采用Multi-Agent架构，避免主线任务丢失和角色边界限定。**

### Skill 一览

| Skill | 目录 | 职责 | 产出 |
|-------|------|------|------|
| **iris-software-product-reviewer** | `.cursor/skills/iris-software-product-reviewer/` | 代码与产品多维评审 | `REV-*`、`REC-*` → `docs/reviews/` |
| **iris-product-upgrade-planner** | `.cursor/skills/iris-product-upgrade-planner/` | 用户诉求 + REC 合成升级规格 | `UPG-*`、`REQ-*` → `docs/upgrades/` |
| **iris-ui-designer** | `.cursor/skills/iris-ui-designer/` | UI/UX 设计简报（Iris 品牌） | `DES-*` → `docs/design/` |
| **iris-product-iteration-orchestrator** | `.cursor/skills/iris-product-iteration-orchestrator/` | 编排以上三阶段并汇总人工评审包 | `ITER-*` → `docs/iterations/` |

### 工作流

```
用户输入（体验 + 需求）
    ↓
@iris-product-iteration-orchestrator   ← 推荐：一键跑全流程
    ├─ Phase 1  @iris-software-product-reviewer  →  REV / REC
    ├─ Phase 2  @iris-product-upgrade-planner     →  UPG / REQ
    ├─ Phase 3  @iris-ui-designer                 →  DES（UI 类 UPG 条目）
    └─ Phase 4  汇总 ITER 人工评审包 → 停步，待批准
    ↓
人工批准 ITER 后 →  Implement UPG-FEAT-001 等开发任务
```

也可单独调用某一 skill，例如只做代码评审（`@iris-software-product-reviewer`）或只写升级说明（`@iris-product-upgrade-planner`，建议已有 `REV-*`）。

### 调用示例

```
@iris-product-iteration-orchestrator

【体验】练习启动慢，像卡死
【需求】更像 Iris 学姐聊天，增加学习 streak
【约束】V2 先做 Web
请跑完整迭代流程，输出人工评审包，不要写代码
```

追溯关系：`REQ` → `REC` → `UPG` → `DES` → `ITER`；各 skill 的 schema 见对应目录下的 `output-schema.md`。

---

## 🤝 贡献

PR 与 Issue 都欢迎。在大改之前请读一下 [`CONTRIBUTING.md`](CONTRIBUTING.md) 里的"设计铁律" —— 这些约束让代码可演进而不腐化。

商业使用请先看 [`LICENSE`](LICENSE) (MIT)。

---

## 📚 文档导览

| 类型 | 文档 |
|------|------|
| 设计原则与演进路线 | [`docs/REQUIREMENTS_AND_DESIGN.md`](docs/REQUIREMENTS_AND_DESIGN.md) |
| Docker 部署 + 服务交互 | [`docs/deploy.md`](docs/deploy.md) |
| HTTPS 与证书 | [`docs/https.md`](docs/https.md) |
| 听力 TTS 接入 | [`docs/listening.md`](docs/listening.md) |
| 迭代评审包 (REV/UPG/DES/ITER) | [`docs/iterations/`](docs/iterations/) |
| Cursor Agent Skills 定义 | [`.cursor/skills/`](.cursor/skills/) |

---

<div align="center">

<sub>Made for English learners · Iris keeps it warm, concise, and encouraging ☕</sub>

</div>
