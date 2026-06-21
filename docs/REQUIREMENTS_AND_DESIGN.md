# Iris 英语老师 · 项目需求与设计文档

> 本文档记录**产品目标**、**技术选型**、**目标架构**、**演进路线**与**工程原则**，供项目回顾、协作与迁移使用。  
> 面向用户的快速上手说明见根目录 [README.md](../README.md)。

---

## 产品目标

打造一位能**出题、判分、记错题、间隔复习、自然对话纠错**的 AI 英语老师（Iris）。学习流程以确定性逻辑为主导，LLM 负责生成与对话；所有能力可复现、可审计、可评测。

**核心学习闭环：**

```
出题 → 判分 → 错题本 → SRS 复习 → 对话纠错
```

**当前阶段：V1 🚧** — Web 应用（FastAPI + Next.js + LangGraph）已接入，CLI V0 仍可用。

---

## 关键技术选型

### 1. 后端语言：Python

Python 是正确选型，而非「沿用旧代码」。LangGraph、CrewAI、LlamaIndex、DSPy、RAG/Agent 框架与评测工具在 Python 生态最成熟；TypeScript 版 LangGraph.js 长期落后一个身位。本产品依赖 LLM 编排，Python 几乎被需求锁定。

### 2. 前端：Next.js（React + TypeScript）

行业主流、SSR、生态与组件库齐全。后端 Python + 前端 TypeScript 是当下生产级 AI 应用的标准组合，各取所长，不必强求统一语言。

### 3. 编排框架：LangGraph 做骨架，CrewAI 只做局部子流程

| | LangGraph | CrewAI |
|---|---|---|
| **模型** | 图 / 状态机（node + edge + 持久化 state） | 多角色 Agent 自治协作 |
| **控制力** | 强：路由由代码决定，可复现、可审计 | 弱：Agent 自行决定协作，过程难复现 |
| **适配场景** | ✅ 教学流程确定性主导（出题→判分→路由→复习） | ⚠️ 自治性破坏「可审计」 |
| **Human-in-the-loop** | 原生支持（checkpointer） | 较弱 |

**结论：** 用 LangGraph 把整个学习会话建成一张状态图 —— 与「能力 / 难度 / SRS / 路由 = 代码算，LLM 只做生成」的设计铁律天然契合。CrewAI 留给个别多角色协作子任务（如出题者 + 审校者 + 难度标注者联合产题），作为图里的一个节点，而非系统骨架。

---

## 目标架构（生产形态）

```
┌─────────────────────────────────────────────────────────┐
│  前端  Next.js (React + TS)  · 做题 / 对话 / 复习 / 统计 UI │
│        SSE / WebSocket 流式接收对话与反馈                   │
└───────────────┬─────────────────────────────────────────┘
                │ REST + SSE/WS (OpenAPI 契约)
┌───────────────▼─────────────────────────────────────────┐
│  API 层  FastAPI (async)  · 认证 / 鉴权 / 限流 / 请求校验  │
└───────────────┬─────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────┐
│  编排层  LangGraph  ── 学习会话状态机                       │
│    plan → generate → grade → feedback → route(复习/继续)   │
│    · checkpointer 持久化会话状态  · human-in-the-loop       │
│    · 节点内调用：出题插件 / 判分(确定性) / Teacher 对话       │
└───┬───────────────┬───────────────┬──────────────────────┘
    │               │               │
┌───▼────┐   ┌──────▼──────┐   ┌────▼─────────────────────┐
│ 领域服务 │   │  LLM 网关     │   │  异步任务  Celery / Arq    │
│ (纯逻辑) │   │ LiteLLM 抽象 │   │  预生成题 / 批量评测 / SRS 提醒│
│ 能力/SRS │   │ MiniMax/其他 │   └──────────────────────────┘
│ 确定性算 │   └──────────────┘
└───┬────┘
    │
┌───▼──────────────────────────────────────────────────────┐
│  数据层  Postgres + pgvector(关系+向量一体) · Redis(缓存/队列)│
│          对象存储 S3 兼容(听力 / 口语音频)                    │
└──────────────────────────────────────────────────────────┘
        ▲
┌───────┴──────────────────────────────────────────────────┐
│  横切：可观测(Langfuse/LangSmith trace+eval) · 配置/密钥 ·  │
│        CI/CD(GitHub Actions) · 容器化(Docker)               │
└──────────────────────────────────────────────────────────┘
```

### 各层选型理由

| 层 | 选型 | 理由 |
|---|---|---|
| **API** | FastAPI | async、Pydantic 类型校验、自动 OpenAPI 文档；前端可据此生成类型，前后端契约统一 |
| **数据** | Postgres + pgvector | 关系数据与向量检索一套库搞定；现有 `Store` 接口与 `search_text` 字段为此预埋。Redis 做缓存 / 会话 / 任务队列 |
| **LLM 网关** | LiteLLM（或自建 provider 抽象） | 一个接口屏蔽 MiniMax / Anthropic / OpenAI 差异，即 `llm.py`「唯一接缝」的工业化版本；换模型、fallback、token 成本统计均在此层 |
| **异步任务** | Celery / Arq | 出题预生成（减少用户等待）、夜间批量评测、SRS 到期提醒推送 |
| **可观测 + 评测** | Langfuse（可自托管）或 LangSmith | 每次出题 / 对话留 trace，支持离线评测（判分准确率、出题质量、对话质量）；V1 即应接入，否则无法量化 prompt / 模型改动效果 |

---

## 演进路线：V0 → V4

每期交付对齐 [`tutor/interfaces.py`](../tutor/interfaces.py) 中预留的 Protocol，从实际体验出发逐步升级，不跳步。

| 期次 | 主题 | 关键交付 | 框架 / 接口 |
|---|---|---|---|
| **V0** ✅ | 核心闭环 | CLI：出题 / 判分 / 错题 / SRS / 对话；SQLite | 当前代码库 |
| **V1** | 生产骨架 | FastAPI + Postgres/pgvector + Next.js；`engine` 重写为 LangGraph 图；多用户 + 认证；Langfuse 可观测；自适应难度（Elo / IRT） | LangGraph、`AbilityModel` |
| **V2** | 编排深化 | 完整 session 状态机（规划→出题→判分→反馈→复习路由）；流式对话；human-in-the-loop；语义检索相似错题 / 题；情绪感知调节奏 | LangGraph checkpointer、`Retriever` + pgvector、`AffectEstimator` |
| **V3** | 多题型 + 多模态 | 听力 / 口语（ASR + TTS + 音频存储）、写作批改；CrewAI 子流程多角色出题评审；课程规划 | CrewAI（局部）、`CurriculumPlanner`、新 `ActivityPlugin` |
| **V4** | 规模化 + 智能化 | A/B 与在线学习、个性化推荐、DSPy 自动优化 prompt、RAG 接教材 / 真题库、移动端、计费、监控告警 | DSPy、RAG、K8s / 云托管 |

### V0：当前实现

| 能力 | 状态 | 续做时接入 |
|---|---|---|
| 出题 / 判分 / 错题本 / SRS / 对话 | ✅ 已实现 | — |
| 自适应难度（Elo） | 预留 | `interfaces.AbilityModel` → 替换 `practice` 中写死的 difficulty |
| 语义检索（搜历史题） | 预留 | `interfaces.Embedder` + `Retriever`；`items` 表已留 `search_text` |
| 情绪感知 | 预留 | `interfaces.AffectEstimator`；`attempts` 已记 latency / affect 字段 |
| 课程规划 | 预留 | `interfaces.CurriculumPlanner` + `sessions` 表 |
| 新题型（听 / 读 / 词汇 / 写作） | 预留 | 仿 [`plugins/grammar.py`](../tutor/plugins/grammar.py) 写插件并注册 |
| 多人 / Postgres / 向量 | 预留 | `Store` 换 PG 实现，接口不变；表已带 `user_id` |

### V1 起的变化要点

- **交互**：CLI → Web（Next.js），API 契约由 OpenAPI 统一定义。
- **编排**：[`engine.py`](../tutor/engine.py) 逻辑迁入 LangGraph 状态图；确定性节点（判分、SRS、路由）与 LLM 节点（出题、对话）边界清晰。
- **持久化**：SQLite → Postgres + pgvector；`Store` Protocol 不变，换实现类即可。
- **LLM**：[`llm.py`](../tutor/llm.py) 演进为 LiteLLM 网关，上层仍只依赖 `LLMClient` Protocol。
- **可观测**：从 V1 起接入 Langfuse / LangSmith，trace 覆盖每次 LLM 调用。

### 迭代原则

1. **先体验、后能力** — 每期有可感知的用户价值，再叠算法与基础设施。
2. **接口不变、实现可换** — `contracts.py` + `interfaces.py` 是迁移锚点；重写时保留 Protocol，替换实现类。
3. **V0 数据可迁移** — `attempts` append-only 设计保证历史作答可导入 Postgres 并重算能力 / SRS。

---

## 工程原则（各期不变）

1. **确定性逻辑与 LLM 严格分离** — 能力、SRS、路由用代码算（可复现、可审计）；LLM 只做生成。LangGraph 中体现为「普通节点 vs LLM 节点」。
2. **契约优先** — Pydantic 模型 + OpenAPI schema 作为前后端、各服务之间的唯一语言；[`contracts.py`](../tutor/contracts.py) 是领域契约地基。
3. **append-only 真相源** — `attempts` 只追加，所有算法都能从它重算。这是数据正确性的地基。
4. **Provider 抽象** — LLM 永远藏在网关后面，换模型不影响业务逻辑。
5. **可观测 + 可评测先行** — 没有 trace 和 eval 的 LLM 产品是黑盒，迭代会失控。

---

## V1 已实现能力（Web）

| 能力 | 说明 |
|------|------|
| Web UI | Next.js 练习 Hub、一屏一题、闪卡复习、对话界面 |
| 四技能练习 | 语法 / 阅读 / 听力 / 写作（卡片流统一体验） |
| 题库检索 | `/library` 按 Skill 筛选历史题目 |
| 多用户 | JWT 注册 / 登录 |
| LangGraph | 练习会话 `select_difficulty → generate` 状态图 |
| 自适应难度 | `EloAbilityModel` 根据作答更新能力值 |
| 听力 TTS | Kokoro 本地 TTS + MinIO 音频存储（见 [listening.md](listening.md)） |
| FastAPI | REST + OpenAPI 契约 |
| Docker 部署 | `scripts/sync-deploy.ps1` 一键同步 Ubuntu |

---

## 开发与部署（详细）

### 本机开发

**后端：**

```bash
pip install -r requirements.txt
export MINIMAX_API_KEY=...
export TUTOR_JWT_SECRET=change-me
uvicorn tutor.api.main:app --reload --port 8000
```

**前端：**

```bash
cd web && cp .env.local.example .env.local && npm install && npm run dev
```

### Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
```

详见 [deploy.md](deploy.md)、[listening.md](listening.md)。

### 局域网部署（Windows → Ubuntu）

```powershell
Copy-Item deploy.env.example deploy.env
Copy-Item .env.example .env
.\scripts\sync-deploy.ps1
```

---

## V0 快速开始（CLI）

```bash
pip install -r requirements.txt
export MINIMAX_API_KEY=...
python -m tutor.cli practice --n 5
python -m tutor.cli review
python -m tutor.cli chat
python -m tutor.cli stats
```

无需 key 验证主链路：`python smoke_test.py`

### 换模型 / 区域

| 变量 | 默认 | 说明 |
|---|---|---|
| `TUTOR_MODEL` | `MiniMax-M2.7` | 可改 `MiniMax-M3` 等 |
| `TUTOR_BASE_URL` | `https://api.minimax.io/v1` | 国内换 `https://api.minimaxi.com/v1` |
| `MINIMAX_API_KEY` | — | 也认 `TUTOR_API_KEY` |

---

## 代码结构

```
tutor/
  contracts.py      # 领域 I/O 契约
  interfaces.py     # 各组件 Protocol
  config.py         # 配置
  llm.py            # LLM 客户端（唯一与模型通信处）
  store.py          # 持久层
  scheduler.py      # Leitner SRS
  plugins/          # 题型插件（grammar / reading / listening / writing）
  teacher.py        # 对话 + 自然纠错
  engine.py         # 核心逻辑
  graph/            # LangGraph 练习图
  api/              # FastAPI 路由
web/                # Next.js 前端
```

### 接缝与迁移对照

| 接缝（Protocol） | V0 实现 | 目标实现（V1+） |
|---|---|---|
| `LLMClient` | `llm.py` | LiteLLM 网关 |
| `Store` | `SqliteStore` | `PostgresStore` + pgvector |
| `Scheduler` | `LeitnerScheduler` | 同左（可扩展 FSRS） |
| `ActivityPlugin` | `GrammarPlugin` | + 听力 / 阅读 / 写作等插件 |
| `Teacher` | `teacher.py` | 同左，接入流式输出 |
| `AbilityModel` | Elo（V1） | Elo / IRT |
| `Embedder` + `Retriever` | 未实现 | pgvector（V2） |

---

## 相关文档索引

| 文档 | 说明 |
|------|------|
| [README.md](../README.md) | 项目主页与快速开始 |
| [deploy.md](deploy.md) | Docker 部署与服务交互 |
| [listening.md](listening.md) | 听力 TTS 三层降级 |
| [iterations/INDEX.md](iterations/INDEX.md) | 迭代评审包索引 |
| [design/](design/) | UI/UX 设计简报 |
| [upgrades/](upgrades/) | 产品升级规格 |

### 代码锚点

| 关注点 | 路径 |
|---|---|
| 领域数据形状 | [`tutor/contracts.py`](../tutor/contracts.py) |
| 可替换接缝定义 | [`tutor/interfaces.py`](../tutor/interfaces.py) |
| LLM 接入 | [`tutor/llm.py`](../tutor/llm.py) |
| 题型插件范例 | [`tutor/plugins/grammar.py`](../tutor/plugins/grammar.py) |
| 核心业务流程 | [`tutor/engine.py`](../tutor/engine.py) |

---

## 下一步（V1 → V2）

1. **积累真实数据** — 验证四技能闭环与 SRS 体验。
2. **LangGraph 深化** — 完整 session 状态机 + checkpointer。
3. **接入 Langfuse** — trace 每次 LLM 调用。
4. **语义检索** — pgvector 相似题 / 错题推荐。
5. **流式对话** — SSE 降低首字延迟。
