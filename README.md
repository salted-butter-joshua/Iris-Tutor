<p align="center">
  <strong>Iris · 你的 AI 英语老师</strong><br/>
  <sub>Adaptive English tutor — practice, review, and chat with natural correction</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Next.js-14-000?logo=next.js&logoColor=white" alt="Next.js"/>
  <img src="https://img.shields.io/badge/LangGraph-编排-6366F1" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Docker-部署-2496ED?logo=docker&logoColor=white" alt="Docker"/>
</p>

---

**Iris** 是一款面向中文母语 **B1–B2** 学习者的自适应英语练习产品。  
LLM 负责**出题与对话**，判分、错题本、间隔复习与难度路由由**确定性代码**驱动 —— 可复现、可审计、可迭代。

> 个人开源项目 · 从 CLI MVP 演进到 Web 全栈 · 持续迭代中

---

## ✨ 功能概览

| 模块 | 说明 |
|------|------|
| **四技能练习 Hub** | 语法 / 阅读 / 听力 / 写作 — 统一卡片流，一屏一题 |
| **AI 对话** | 与 Iris 英文聊天，**自然纠错（Recast）** + 中文讲解 |
| **间隔复习** | Leitner 闪卡复习到期错题 |
| **自适应难度** | Elo 能力模型，按作答动态调题 |
| **题库检索** | 按 Skill 浏览历史题目 |
| **学习统计** | 正确率、能力值、各技能进度 |
| **听力 TTS** | Kokoro 本地合成 + MinIO 存储，浏览器可重听 / 变速 |
| **CLI（V0）** | 命令行仍可练习 / 复习 / 对话，便于调试 |

**学习闭环：**

```
出题 → 判分 → 错题本 → SRS 复习 → 对话纠错
```

---

## 🖥 界面展示

<p align="center">
  <img src="docs/assets/screenshots/hub.png" alt="练习 Hub" width="720"/>
  <br/><sub>练习 Hub · 听 / 说 / 读 / 写 / 语法五维卡片 + 能力值</sub>
</p>

### 登录

<p align="center">
  <img src="docs/assets/screenshots/login.png" alt="登录页" width="720"/>
</p>

### 四技能练习 · 一屏一题

<p align="center">
  <img src="docs/assets/screenshots/practice-grammar.png" alt="语法练习" width="360"/>
  &nbsp;
  <img src="docs/assets/screenshots/practice-listening.png" alt="听力练习" width="360"/>
</p>
<p align="center">
  <img src="docs/assets/screenshots/practice-writing.png" alt="写作练习" width="360"/>
</p>
<p align="center"><sub>语法四选一 · 听力播放器（重听 / 慢速）· 写作 AI 批改</sub></p>

### 对话 · 自然纠错

<p align="center">
  <img src="docs/assets/screenshots/chat.png" alt="对话页" width="720"/>
</p>

### 复习 · 统计 · 题库

<p align="center">
  <img src="docs/assets/screenshots/review.png" alt="错题复习" width="240"/>
  &nbsp;
  <img src="docs/assets/screenshots/stats.png" alt="学习统计" width="240"/>
  &nbsp;
  <img src="docs/assets/screenshots/library.png" alt="题库检索" width="240"/>
</p>
<p align="center"><sub>Leitner 闪卡复习 · 四维能力统计 · 按题型 / 考点检索</sub></p>

> 截图来自部署环境自动采集。重新生成：`cd web && npm run screenshots`

---

## 🏗 技术架构

```
Next.js (web)  ──REST──►  FastAPI (api)
                              │
                    LangGraph 练习状态机
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
         ActivityPlugin   LLM (MiniMax)   Postgres + Redis
         确定性判分/SRS                    MinIO + Kokoro TTS
```

| 层级 | 技术 |
|------|------|
| 前端 | Next.js 14 · React · TypeScript · Tailwind CSS |
| 后端 | FastAPI · Pydantic · LangGraph |
| 数据 | PostgreSQL (pgvector) · Redis · MinIO |
| AI | MiniMax（OpenAI 兼容接口）· Kokoro-82M（听力 TTS） |
| 部署 | Docker Compose · 一键同步 Ubuntu |

设计细节与演进路线见 **[项目需求与设计文档](docs/REQUIREMENTS_AND_DESIGN.md)**。

---

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- [MiniMax API Key](https://platform.minimaxi.com)（练习 / 对话）
- Docker（可选，推荐生产部署）

### 1. 克隆 & 配置

```bash
git clone https://github.com/yourname/english-teacher.git
cd english-teacher

cp .env.example .env          # 填写 MINIMAX_API_KEY、TUTOR_JWT_SECRET
cd web && cp .env.local.example .env.local
```

### 2. 启动后端

```bash
pip install -r requirements.txt
uvicorn tutor.api.main:app --reload --port 8000
```

API 文档：http://127.0.0.1:8000/docs

### 3. 启动前端

```bash
cd web && npm install && npm run dev
```

浏览器打开 http://localhost:3000 → 注册 → 开始练习。

### 4. Docker 一键部署

```bash
docker compose up -d --build
```

| 服务 | 端口 | 说明 |
|------|------|------|
| web | 3000 | 前端 |
| api | 8000 | 后端 API |
| postgres | 5432 | 数据库 |
| redis | 6379 | 缓存 |
| minio | 9000 | 听力音频存储 |
| kokoro | 8500 | 本地 TTS |

详见 [docs/deploy.md](docs/deploy.md) · [docs/listening.md](docs/listening.md)

### 5. CLI（开发者）

```bash
export MINIMAX_API_KEY=...
python -m tutor.cli practice --n 5
python -m tutor.cli review
python -m tutor.cli chat
python smoke_test.py   # 无需 API Key 的 mock 全链路测试
```

---

## 📁 项目结构

```
english-teacher/
├── tutor/              # Python 后端：插件、引擎、API、LangGraph
│   ├── plugins/        # 题型插件（grammar / reading / listening / writing）
│   ├── graph/          # LangGraph 练习图
│   └── api/            # FastAPI 路由
├── web/                # Next.js 前端
├── scripts/            # 部署、诊断、Kokoro 微服务
├── docs/               # 需求设计、部署、迭代文档
└── docker-compose.yml
```

---

## 📚 文档

| 文档 | 内容 |
|------|------|
| [docs/REQUIREMENTS_AND_DESIGN.md](docs/REQUIREMENTS_AND_DESIGN.md) | **产品需求 · 架构设计 · 演进路线** |
| [docs/deploy.md](docs/deploy.md) | Docker 部署与服务交互 |
| [docs/listening.md](docs/listening.md) | 听力 TTS 接入说明 |
| [docs/iterations/](docs/iterations/) | 迭代评审与实施记录 |

---

## 🗺 路线图

| 阶段 | 状态 | 重点 |
|------|------|------|
| V0 CLI 闭环 | ✅ | 出题 / 判分 / SRS / 对话 |
| V1 Web 骨架 | 🚧 | FastAPI + Next.js + 多用户 + Elo |
| V2 四技能 + 检索 | 🚧 | Hub / 阅读 / 听力 / 写作 / 题库 |
| V3 多模态深化 | 📋 | 口语 ASR、流式对话、CrewAI 出题评审 |
| V4 规模化 | 📋 | RAG 教材、DSPy、移动端 |

---

## 🤝 关于本项目

这是个人学习与实验性质的 AI 教育项目，代码与文档随使用体验持续迭代。  
欢迎 Issue / PR 讨论产品设计或实现细节。

**核心设计原则：**

- 确定性逻辑与 LLM 严格分离
- 契约优先（Pydantic + OpenAPI）
- append-only 作答记录，算法可重算
- Provider 抽象，换模型不改业务

---

<p align="center">
  <sub>Made with ☕ for English learners · Iris keeps it warm, concise, and encouraging</sub>
</p>
