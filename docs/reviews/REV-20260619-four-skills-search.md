---
review:
  id: REV-20260619-four-skills-search
  project: Iris English Teacher
  scope: 听说读写能力覆盖、题型检索、练习入口与数据层检索能力
  base_ref: main / V1
  generated_at: "2026-06-19T18:00:00Z"
summary:
  total: 10
  by_priority:
    critical: 0
    high: 4
    medium: 5
    low: 1
  by_category:
    architecture: 2
    functionality: 4
    ux: 2
    brand: 1
    performance: 1
    engineering: 1

items:
  - id: REC-FEAT-001
    category: functionality
    priority: high
    status: open
    title: 练习链路仅绑定 grammar 题型
    tags: [grammar, plugin, api]
    paths: ["tutor/api/routes/practice.py", "tutor/api/deps.py"]
    handoff: iris-product-upgrade-planner
  - id: REC-FEAT-002
    category: functionality
    priority: high
    status: open
    title: Skill 枚举已预留听说读写但无插件实现
    tags: [listening, reading, writing, speaking]
    paths: ["tutor/contracts.py", "tutor/plugins/"]
    handoff: iris-product-upgrade-planner
  - id: REC-FEAT-003
    category: functionality
    priority: high
    status: open
    title: 无题库检索 API 与前端入口
    tags: [search, filter, concept_code]
    paths: ["tutor/store_pg.py", "web/src/"]
    handoff: iris-product-upgrade-planner
  - id: REC-ARCH-001
    category: architecture
    priority: medium
    status: open
    title: Retriever/pgvector 仅预留未落地
    tags: [pgvector, retriever, search_text]
    paths: ["tutor/interfaces.py", "scripts/init_postgres.sql"]
    handoff: iris-product-upgrade-planner
  - id: REC-UX-001
    category: ux
    priority: high
    status: open
    title: 练习页与导航未体现多能力维度
    tags: [practice, navigation]
    paths: ["web/src/app/practice/page.tsx", "web/src/components/AppShell.tsx"]
    handoff: iris-ui-designer
  - id: REC-BRAND-001
    category: brand
    priority: medium
    status: open
    title: 产品叙事仍为语法练习非四维能力
    tags: [positioning, four-skills]
    paths: ["web/src/app/practice/page.tsx", "README.md"]
    handoff: iris-ui-designer
  - id: REC-FEAT-004
    category: functionality
    priority: medium
    status: open
    title: 对话页未与结构化口语练习打通
    tags: [speaking, chat]
    paths: ["web/src/app/chat/page.tsx", "tutor/api/routes/chat.py"]
    handoff: iris-product-upgrade-planner
  - id: REC-PERF-001
    category: performance
    priority: medium
    status: open
    title: 出题同步阻塞请求线程
    tags: [llm, latency]
    paths: ["tutor/api/routes/practice.py", "tutor/graph/practice_graph.py"]
    handoff: iris-product-upgrade-planner
  - id: REC-ARCH-002
    category: architecture
    priority: medium
    status: open
    title: 统计仅暴露 grammar 能力分
    tags: [ability, stats]
    paths: ["tutor/api/routes/stats.py", "tutor/ability.py"]
    handoff: iris-product-upgrade-planner
  - id: REC-ENG-001
    category: engineering
    priority: low
    status: open
    title: items 表无全文/向量检索索引策略文档
    tags: [index, postgres]
    paths: ["scripts/init_postgres.sql"]
    handoff: development
---

# 评审摘要 · Iris English Teacher

**结论**：V1 主链路（语法卡片练习 + 复习 + 对话 + 统计）已跑通，卡片交互形态可用。但**听说读写仅语法实装**；`Skill` 与 `search_text`、pgvector 均为预埋，**无题型/考点检索**。用户「全方位能力提升」与「按题型检索」诉求与现状差距明确，宜 V2 先做**能力入口 + 题库检索 + 阅读/听力插件 MVP**，口语/写作分阶段。

**优先三件事**：① 练习 API/注册表支持多 Skill ② 题库列表/筛选 API + 前端 ③ 阅读/听力最小插件 + 四维能力仪表盘。

## 建议索引

| ID | 优先级 | 分类 | 标题 | 状态 |
|----|--------|------|------|------|
| REC-FEAT-001 | high | functionality | 练习链路仅绑定 grammar | open |
| REC-FEAT-002 | high | functionality | 听说读写枚举无插件 | open |
| REC-FEAT-003 | high | functionality | 无题库检索 API/入口 | open |
| REC-ARCH-001 | medium | architecture | Retriever/pgvector 未落地 | open |
| REC-UX-001 | high | ux | 练习页未体现多能力 | open |
| REC-BRAND-001 | medium | brand | 叙事仍为语法练习 | open |
| REC-FEAT-004 | medium | functionality | 对话与口语练习未打通 | open |
| REC-PERF-001 | medium | performance | 出题同步阻塞 | open |
| REC-ARCH-002 | medium | architecture | 统计仅 grammar 能力 | open |
| REC-ENG-001 | low | engineering | 检索索引策略缺失 | open |

---

## REC-FEAT-001 · 练习链路仅绑定 grammar 题型

- **分类**: functionality
- **优先级**: high
- **标签**: `#grammar` `#plugin` `#api`
- **现状**: `practice.py` 中 `registry.get(Skill.grammar)` 硬编码；`deps.py` 仅 `register(GrammarPlugin)`；请求体无 `skill` 字段。
- **建议**: `PracticeStartRequest` 增加 `skill`；路由按 skill 取插件；`build_practice_graph` 已支持 skill 参数，需 API 层透传。
- **收益**: 插件体系可扩展，不必改核心图即可上新题型。
- **关联**: `tutor/api/routes/practice.py`, `tutor/api/deps.py`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-002 · Skill 枚举已预留听说读写但无插件实现

- **分类**: functionality
- **优先级**: high
- **标签**: `#listening` `#reading` `#writing` `#speaking`
- **现状**: `contracts.Skill` 含 grammar/speaking/listening/reading/vocab/writing；`plugins/` 仅 `grammar.py`；README V3 规划多模态但未进入 V1。
- **建议**: 按 `grammar.py` 模式新增 `reading.py`（篇章+选择）、`listening.py`（音频 URL + 题）；写作可先 LLM 批改插件；口语除 chat 外增加结构化跟读/复述题型。
- **收益**: 对齐「听说读写」产品目标，复用同一 engine/Store/SRS。
- **关联**: `tutor/contracts.py`, `tutor/plugins/`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-003 · 无题库检索 API 与前端入口

- **分类**: functionality
- **优先级**: high
- **标签**: `#search` `#filter` `#concept_code`
- **现状**: `items` 表有 `skill`、`concept_code`、`search_text` 及 `idx_items_skill`；Store 无 `list_items`/`search_items`；前端无题库/筛选页。
- **建议**: Store 增加分页查询（skill、concept_code、keyword 前缀/ILIKE）；API `GET /api/items`；前端「题库」页支持按题型、考点标签筛选。
- **收益**: 满足用户按语法/题型回顾与专项练习，支撑错题关联与教师场景。
- **关联**: `tutor/store_pg.py`, `scripts/init_postgres.sql`, `web/src/`
- **可交给**: iris-product-upgrade-planner

## REC-ARCH-001 · Retriever/pgvector 仅预留未落地

- **分类**: architecture
- **优先级**: medium
- **标签**: `#pgvector` `#retriever` `#search_text`
- **现状**: `init_postgres.sql` 启用 `vector` 扩展；`interfaces.Retriever` 定义 `search()`；`GeneratedItem.search_text` 入库但无 Embedder/检索实现。
- **建议**: V2.1 增加 `embedding vector` 列 + `PgRetriever`；V2.0 先用 SQL 筛选 + `search_text` ILIKE 满足结构化检索。
- **收益**: 先快后准：结构化筛选立即可用，语义检索后续增强。
- **关联**: `tutor/interfaces.py`, `scripts/init_postgres.sql`
- **可交给**: iris-product-upgrade-planner

## REC-UX-001 · 练习页与导航未体现多能力维度

- **分类**: ux
- **优先级**: high
- **标签**: `#practice` `#navigation`
- **现状**: `practice/page.tsx` 标题「语法练习」；`AppShell` 导航仅「练习」单入口，无听/说/读/写分栏或能力选择。
- **建议**: 练习 hub：四维能力卡片 + 当前仅 grammar 可用的状态标识；选中 skill 再进入卡片流。
- **收益**: 用户感知产品边界与成长路径，卡片形态可保留。
- **关联**: `web/src/app/practice/page.tsx`, `web/src/components/AppShell.tsx`
- **可交给**: iris-ui-designer

## REC-BRAND-001 · 产品叙事仍为语法练习非四维能力

- **分类**: brand
- **优先级**: medium
- **标签**: `#positioning` `#four-skills`
- **现状**: 首屏与练习页文案聚焦语法；README 闭环含对话但未在 UI 串联「读写听说」成长故事。
- **建议**: 定位升级为「四维英语能力陪练」；统计页展示四维雷达或进度条（未实装维度标「即将上线」）。
- **收益**: 与用户「全方位」期望对齐，保留 Iris 温暖人设。
- **关联**: `web/src/app/practice/page.tsx`, `README.md`
- **可交给**: iris-ui-designer

## REC-FEAT-004 · 对话页未与结构化口语练习打通

- **分类**: functionality
- **优先级**: medium
- **标签**: `#speaking` `#chat`
- **现状**: `chat` 路由提供自由对话 + recast；`Skill.speaking` 无独立练习插件；口语能力未纳入练习闭环（出题→判分→错题）。
- **建议**: 增加 SpeakingPlugin（跟读评分 ASR 或自评+LLM）或把 chat 会话中的纠错写入 errors 表统一复习。
- **收益**: 「说」进入可度量、可复习闭环，而非仅聊天。
- **关联**: `web/src/app/chat/page.tsx`, `tutor/api/routes/chat.py`
- **可交给**: iris-product-upgrade-planner

## REC-PERF-001 · 出题同步阻塞请求线程

- **分类**: performance
- **优先级**: medium
- **标签**: `#llm` `#latency`
- **现状**: `/api/practice/start` 在 threadpool 内 `graph.invoke` 同步调 LLM，首题等待 20–40s。
- **建议**: 异步 job + 前端进度；或多题批量预生成缓存。
- **收益**: 多 skill 后等待更长，检索/选题需与异步出题协同。
- **关联**: `tutor/api/routes/practice.py`
- **可交给**: iris-product-upgrade-planner

## REC-ARCH-002 · 统计仅暴露 grammar 能力分

- **分类**: architecture
- **优先级**: medium
- **标签**: `#ability` `#stats`
- **现状**: `stats.py` 返回 `ability_grammar`；`learner_ability` 表支持多 scope_key 但未按 skill 聚合展示。
- **建议**: `StatsOut` 扩展四维 ability；Elo 按 skill 更新（已有 `AbilityModel` 按 skill 设计）。
- **收益**: 用户看见「听说读写」各自进步，驱动专项练习。
- **关联**: `tutor/api/routes/stats.py`, `web/src/app/stats/page.tsx`
- **可交给**: iris-product-upgrade-planner

## REC-ENG-001 · items 表无全文/向量检索索引策略文档

- **分类**: engineering
- **优先级**: low
- **标签**: `#index` `#postgres`
- **现状**: 仅有 `(skill, difficulty)` 索引；`concept_code`、`search_text` 无索引；大数据量下筛选可能变慢。
- **建议**: 增加 `(skill, concept_code)` 索引；`search_text` GIN/trgm 或迁移向量列后 ivfflat。
- **收益**: 题库检索性能可预期。
- **关联**: `scripts/init_postgres.sql`
- **可交给**: development

---

## 功能增量 backlog

| ID | 功能点 | 用户价值 | 复杂度 |
|----|--------|----------|--------|
| FEAT-001 | 阅读选择题插件 | 「读」可练 | M |
| FEAT-002 | 听力音频题插件 | 「听」可练 | L |
| FEAT-003 | 写作短文批改 | 「写」可练 | L |
| FEAT-004 | 口语跟读/结构化说 | 「说」可度量 | XL |

## 暂不处理（本评审）

| ID | 原因 |
|----|------|
| — | 移动端原生 APP 超出 Web V2 范围 |
