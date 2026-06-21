---
upgrade:
  id: UPG-20260619-four-skills-v2
  project: Iris English Teacher
  version_target: V2.0
  source_review: REV-20260619-four-skills-search
  generated_at: "2026-06-19T18:15:00Z"
positioning:
  one_liner: "温暖的四维英语陪练：听、说、读、写在同一套卡片体验里成长"
  audience: "中文母语 B1–B2 自学者，希望全面提升而非只刷语法"
  differentiation: "结构化练习 + SRS 错题 + Iris 对话纠错，卡片流统一各题型"
market:
  category: "AI 语言学习 / EdTech"
  comparables: ["Duolingo", "Speak", "百词斩", "流利说"]
  trend: opportunity
  trend_note: "用户期待 AI 陪练覆盖听说读写；纯语法刷题产品留存偏低。结构化+对话组合是差异化方向（行业常识，待竞品页验证）"
  fit_score: medium-high
summary:
  requirements: 3
  features: 6
  optimizations: 2
  deferred: 2

requirements:
  - id: REQ-001
    priority: P0
    emotion: "觉得产品太窄，只有语法，想全面练英语"
    distilled: "需要听说读写全方位能力提升，不只语法选择题"
  - id: REQ-002
    priority: P0
    emotion: "找不到想练的类型，复习不便"
    distilled: "需要按题型/考点（如语法题）检索和筛选历史题目"
  - id: REQ-003
    priority: P1
    emotion: "卡片形式可以接受"
    distilled: "保留卡片交互，在各能力维度下复用同一练习形态"

items:
  - id: UPG-FEAT-001
    type: feature
    priority: P0
    status: planned
    title: "四维能力练习 Hub"
    sources: [REC-UX-001, REC-BRAND-001, REQ-001, REQ-003]
    handoff: iris-ui-designer
  - id: UPG-FEAT-002
    type: feature
    priority: P0
    status: planned
    title: "题库检索与按题型筛选"
    sources: [REC-FEAT-003, REC-ARCH-001, REQ-002]
    handoff: iris-ui-designer
  - id: UPG-FEAT-003
    type: feature
    priority: P0
    status: planned
    title: "多 Skill 练习 API 与插件注册"
    sources: [REC-FEAT-001, REC-FEAT-002, REQ-001]
    handoff: development
  - id: UPG-FEAT-004
    type: feature
    priority: P1
    status: planned
    title: "阅读题型插件 MVP"
    sources: [REC-FEAT-002, FEAT-001, REQ-001]
    handoff: development
  - id: UPG-FEAT-005
    type: feature
    priority: P1
    status: planned
    title: "听力题型插件 MVP"
    sources: [REC-FEAT-002, FEAT-002, REQ-001]
    handoff: iris-ui-designer
  - id: UPG-FEAT-006
    type: feature
    priority: P1
    status: planned
    title: "四维能力统计仪表盘"
    sources: [REC-ARCH-002, REC-BRAND-001, REQ-001]
    handoff: iris-ui-designer
  - id: UPG-OPT-001
    type: optimization
    priority: P1
    status: planned
    title: "出题异步化与加载体验"
    sources: [REC-PERF-001]
    handoff: iris-ui-designer
  - id: UPG-OPT-002
    type: optimization
    priority: P2
    status: planned
    title: "语义检索 Retriever（pgvector）"
    sources: [REC-ARCH-001, REC-ENG-001]
    handoff: development
---

# 软件升级说明 · Iris V2.0 听说读写与题库检索

## 执行摘要

在**保留卡片练习形态**前提下，V2.0 将 Iris 从「语法练习器」升级为「四维能力陪练」：**练习 Hub 选能力 → 卡片流做题**；新增**题库页**支持按 skill、考点（concept_code）、关键词检索历史题。技术上先打通多 Skill API 与 Store 查询，阅读/听力 MVP 跟进；写作/深度口语放 V2.1。用户检索诉求 V2.0 用 SQL 筛选满足，语义检索 V2.1。

## 用户诉求摘要

| ID | 用户原意（提炼） | 心理/情感 | 优先级 |
|----|------------------|-----------|--------|
| REQ-001 | 不只语法，要听说读写全面提升 | 怕偏科、怕产品太单薄 | P0 |
| REQ-002 | 能按题型/类型找题（如语法题） | 想自主复习、专项突破 | P0 |
| REQ-003 | 卡片形式可以保留 | 熟悉、低学习成本 | P1 |

## 市场与定位

**定位**：温暖的四维英语陪练，卡片流统一各题型体验。  
**对标**：Duolingo（全科闯关）、Speak（口语）、百词斩（专项）—— Iris 差异在 **SRS 错题 + Iris 对话纠错 + 自适应难度** 与同一 Store 闭环。  
**趋势**：机会 — 用户不再满足于单一语法刷题；AI 对话需与结构化练习结合（依据：品类常识，待验证）。  
**受众契合**：中高 — 与 B1–B2 自学定位一致；需 UI 明确四维路径降低「只有语法」感知。

## 升级范围索引

| ID | 类型 | 标题 | 来源 | 优先级 | 状态 |
|----|------|------|------|--------|------|
| UPG-FEAT-001 | feature | 四维能力练习 Hub | REC-UX-001, REQ-001 | P0 | planned |
| UPG-FEAT-002 | feature | 题库检索与筛选 | REC-FEAT-003, REQ-002 | P0 | planned |
| UPG-FEAT-003 | feature | 多 Skill API/插件 | REC-FEAT-001, REC-FEAT-002 | P0 | planned |
| UPG-FEAT-004 | feature | 阅读插件 MVP | REC-FEAT-002 | P1 | planned |
| UPG-FEAT-005 | feature | 听力插件 MVP | REC-FEAT-002 | P1 | planned |
| UPG-FEAT-006 | feature | 四维能力统计 | REC-ARCH-002 | P1 | planned |
| UPG-OPT-001 | optimization | 出题异步化 | REC-PERF-001 | P1 | planned |
| UPG-OPT-002 | optimization | 语义检索 | REC-ARCH-001 | P2 | planned |

---

## UPG-FEAT-001 · 四维能力练习 Hub

- **类型**: feature
- **优先级**: P0
- **来源**: `REC-UX-001`, `REC-BRAND-001`, `REQ-001`, `REQ-003`
- **用户价值**: 一眼看见听/说/读/写路径，选能力再练，不再误以为「只有语法」。
- **方案要点**:
  - `/practice` 改为 Hub：四张能力卡片（听/说/读/写），点击进入对应 skill 练习流
  - 未上线能力显示「即将上线」+ 可跳转对话（说）或题库预习
  - 保留现有 `QuestionCard` 卡片流作为各 skill 子页
- **成功指标**: 用户可在 10s 内进入目标能力练习；语法仍可用且路径清晰
- **可交给**: `iris-ui-designer`

## UPG-FEAT-002 · 题库检索与按题型筛选

- **类型**: feature
- **优先级**: P0
- **来源**: `REC-FEAT-003`, `REC-ARCH-001`, `REQ-002`
- **用户价值**: 按「语法 / 阅读 / …」和考点标签找做过的题，专项复习。
- **方案要点**:
  - API: `GET /api/items?skill=&concept_code=&q=&page=`
  - Store: `list_items` 分页 + ILIKE on `search_text`
  - 前端 `/library` 题库页：筛选器 + 题目列表 +「再练一次」入口
  - 索引: `(skill, concept_code)` + trgm on `search_text`（见 REC-ENG-001）
- **成功指标**: 筛选语法题 < 1s（千级题库）；用户可仅看 `grammar.tense` 等考点
- **可交给**: `iris-ui-designer`

## UPG-FEAT-003 · 多 Skill 练习 API 与插件注册

- **类型**: feature
- **优先级**: P0
- **来源**: `REC-FEAT-001`, `REC-FEAT-002`, `REQ-001`
- **用户价值**: 后端真正支持多题型，而非仅 grammar 硬编码。
- **方案要点**:
  - `PracticeStartRequest.skill` 枚举校验 + registry 动态取插件
  - 注册 ReadingPlugin（V2.0 第二批）；预留 listening/writing 注册位
  - `practice_graph` 已带 skill，API 层透传即可
- **成功指标**: 同一 session 流程对 grammar/reading 均可用 smoke test
- **可交给**: development

## UPG-FEAT-004 · 阅读题型插件 MVP

- **类型**: feature
- **优先级**: P1
- **来源**: `REC-FEAT-002`, `REQ-001`
- **用户价值**: 「读」有篇章理解+选择题，进入四维闭环。
- **方案要点**: 短篇章 + 2–4 道理解/词汇题；payload 扩展 `passage` 字段；`QuestionCard` 支持滚动正文区
- **成功指标**: 可完成一轮阅读练习并进入错题本
- **可交给**: development + `iris-ui-designer`（阅读卡片布局）

## UPG-FEAT-005 · 听力题型插件 MVP

- **类型**: feature
- **优先级**: P1
- **来源**: `REC-FEAT-002`, `REQ-001`
- **用户价值**: 「听」可练；音频+选择题。
- **方案要点**: payload 含 `audio_url`；对象存储或静态托管；前端 `AudioPlayer` + 卡片选项；V2.0 可 TTS 生成或预置样本音频
- **成功指标**: 用户可播放音频并完成判分
- **可交给**: `iris-ui-designer` + development

## UPG-FEAT-006 · 四维能力统计仪表盘

- **类型**: feature
- **优先级**: P1
- **来源**: `REC-ARCH-002`, `REC-BRAND-001`, `REQ-001`
- **用户价值**: 看见各维度能力与练习量，激励专项补弱。
- **方案要点**: `StatsOut` 扩展 listening/speaking/reading/writing ability + 答题数；统计页雷达或四格进度
- **成功指标**: 每维至少显示能力值或「暂无数据」
- **可交给**: `iris-ui-designer`

## UPG-OPT-001 · 出题异步化与加载体验

- **类型**: optimization
- **优先级**: P1
- **来源**: `REC-PERF-001`
- **用户价值**: 点练习不焦虑、不以为卡死。
- **方案要点**: jobId + 轮询/SSE；Hub 与卡片页统一 Loading 文案「Iris 正在准备题目…」
- **成功指标**: 2s 内首屏反馈
- **可交给**: `iris-ui-designer` + development

## UPG-OPT-002 · 语义检索 Retriever（pgvector）

- **类型**: optimization
- **优先级**: P2
- **来源**: `REC-ARCH-001`, `REC-ENG-001`
- **用户价值**: 用自然语言找相似题/错题，而不只精确筛选。
- **方案要点**: embedding 列 + `PgRetriever`；与 UPG-FEAT-002 题库页「智能搜索」Tab 合并
- **成功指标**: 语义 query 返回相关题 top-10
- **可交给**: development

---

## 路线图建议

| 阶段 | 范围 | 目标 |
|------|------|------|
| **V2.0 MVP** | UPG-FEAT-001~003, UPG-FEAT-002, UPG-OPT-001 | Hub + 题库检索 + 多 skill API + grammar 仍默认 |
| **V2.0+** | UPG-FEAT-004, UPG-FEAT-006 | 阅读 + 四维统计 |
| **V2.1** | UPG-FEAT-005, UPG-FEAT-004 增强, REC-FEAT-004 口语闭环 | 听力 + 写作插件 + 口语结构化 |
| **V2.2** | UPG-OPT-002 | 语义检索 |

## 明确不做（本版）

| ID / 项 | 原因 |
|---------|------|
| 原生移动端 APP | Web V2 范围外 |
| CrewAI 多角色出题 | README V3，性价比低于插件 MVP |
| 全量写作长篇批改 | 复杂度高，V2.1 短文先行 |

## 追溯矩阵

| UPG ID | REC / REQ 来源 |
|--------|----------------|
| UPG-FEAT-001 | REC-UX-001, REC-BRAND-001, REQ-001, REQ-003 |
| UPG-FEAT-002 | REC-FEAT-003, REC-ARCH-001, REQ-002 |
| UPG-FEAT-003 | REC-FEAT-001, REC-FEAT-002, REQ-001 |
| UPG-FEAT-004 | REC-FEAT-002, REQ-001 |
| UPG-FEAT-005 | REC-FEAT-002, REQ-001 |
| UPG-FEAT-006 | REC-ARCH-002, REC-BRAND-001, REQ-001 |
| UPG-OPT-001 | REC-PERF-001 |
| UPG-OPT-002 | REC-ARCH-001, REC-ENG-001 |
