---
upgrade:
  id: UPG-20260621-learning-loop
  version: V2.1 → V3.0
  product: Iris English Teacher
  source_reviews:
    - REV-20260621-learning-loop
  user_input: |
    听力无法看原文；写作无记录、要重点词查询；缺单词学习（最大痛点）；
    说应 TTS+麦克风+翻译+对话；需发音标准度专项（标错、矫正、带读）。
  generated_at: "2026-06-21T12:00:00Z"
summary:
  total_items: 12
  p0: 5
  p1: 5
  p2: 2
---

# 升级说明 · 学习闭环（词汇 / 口语 / 发音）

**定位**：在 V2 四技能 MVP 之上，补齐 **「遇生词 → 学会 → 说出来 → 读标准」** 主链路，使 Iris 从「做题工具」升级为 **可长期积累的英语陪练**。

**版本节奏**：

| 版本 | 主题 | 周期（估） |
|------|------|------------|
| V2.1 | 听力原文 + 写作档案 | 1–2 周 |
| V2.2 | 词汇 MVP（查词 / 生词本 / 复习） | 2–4 周 |
| V2.3 | 口语（TTS 引导 + STT + 对话） | 2–3 周 |
| V3.0 | 发音实验室 | 3–4 周 |

---

## 用户诉求转述

| 原话要点 | 心理需求 | 产品回应 |
|----------|----------|----------|
| 听力只能播放，看不到原文 | 听不懂时需要对照学习，而非盲听 | 提交后展示 transcript + 点词查义 |
| 写作练习没有记录 | 需要成就感与复习依据 | 写作本 + 统计纳入主观题 |
| 写作要重点单词查询 | 练写作同时扩词汇 | 批改附带 key_words + 查词入口 |
| **没有单词学习**（最大块） | 词汇薄弱导致读/听/说全面受挫 | **词汇模块 + 全站点词 + SRS** |
| 说只有英文显示，应 TTS+麦克风+翻译+对话 | 要「开口说」而非打字 | Speaking 练习流 + 增强 /chat |
| 发音标准度专项 | 要可量化的纠音与带读 | Pronunciation Lab 独立模块 |

---

## 升级条目

### UPG-FEAT-010 · 听力作答后展示原文

- **优先级**: P0
- **类型**: enhancement
- **来源**: REC-FEAT-010, REC-UX-012
- **描述**: `GradeOut` 与反馈区在 listening 提交后返回并展示 `transcript`；练习进行中仍隐藏。可选「再听 + 高亮当前句」。
- **验收**: 提交前 API 无 transcript；提交后 UI 可展开全文；与 `docs/listening.md` 一致。
- **依赖**: 无

### UPG-FEAT-011 · 写作练习档案与统计

- **优先级**: P0
- **类型**: enhancement
- **来源**: REC-FEAT-011, REC-DATA-010
- **描述**: `stats` 增加主观题计数与写作均分；`GET /api/writing/history` 或扩展 items；Library 写作 Tab 展示作文 + 分数 + 批改。
- **验收**: 完成一次写作后 Dashboard/Library 可见记录；stats 中 `writing_answered ≥ 1`。
- **依赖**: 无

### UPG-FEAT-012 · 词汇 MVP（查词 + 生词本 + 复习）

- **优先级**: P0
- **类型**: new_feature
- **来源**: REC-FEAT-012, REC-ARCH-010
- **描述**:
  - 后端：`VocabularyService`、表 `user_words`、查词 API（Free Dictionary / LLM 兜底）
  - 前端：Hub「词汇」或 `/vocabulary`（今日复习、生词本、搜索）
  - SRS：复用 Leitner，与语法/阅读复习并列
- **验收**: 可搜索查词、收藏、完成一轮词汇复习；生词数 Dashboard 可见。
- **依赖**: 无（可与 UPG-UX-010 并行）

### UPG-UX-010 · 全站点词查义

- **优先级**: P0
- **类型**: enhancement
- **来源**: REC-UX-010
- **描述**: `PassageBlock`、听力 transcript、写作题干支持点击单词 → Popover（音标、释义、例句、收藏）。
- **验收**: 阅读/听力反馈区任意词可查并加入生词本。
- **依赖**: UPG-FEAT-012

### UPG-FEAT-013 · 写作批改重点词

- **优先级**: P1
- **类型**: enhancement
- **来源**: REC-UX-011
- **描述**: WritingPlugin 输出 `key_words: [{word, pos, definition, example}]`；FeedbackPanel 词汇卡片。
- **验收**: 写作提交后可见 ≥1 个重点词及释义。
- **依赖**: UPG-FEAT-012（收藏打通）

### UPG-FEAT-014 · 口语练习流（TTS + STT + 对话）

- **优先级**: P1
- **类型**: new_feature
- **来源**: REC-FEAT-013, REC-BRAND-010
- **描述**:
  1. 用户点「开始」→ TTS 播放情景/问题（复用现有 TTS 链）
  2. 麦克风录音 → STT 转写（显示英文，可选中文对照）
  3. 转写文本送入 `Teacher` 对话，Recast 纠错延续
  4. 路由：`/practice/speaking` 或 Chat 模式切换「语音 / 文字」
- **验收**: 全程无键盘可完成一轮口语对话；STT 失败有浏览器降级提示。
- **依赖**: UPG-ARCH-010

### UPG-ARCH-010 · STT 与发音评分 Provider

- **优先级**: P1
- **类型**: architecture
- **来源**: REC-ARCH-011
- **描述**: `tutor/speech/stt.py`、`pronunciation.py` Protocol；实现：MiniMax/Whisper API、本地 faster-whisper 可选、Web Speech API 前端降级。
- **验收**: 单元测试可 mock STT；配置项 `TUTOR_STT_PROVIDER`。
- **依赖**: 无

### UPG-FEAT-015 · 发音标准度实验室

- **优先级**: P1
- **类型**: new_feature
- **来源**: REC-FEAT-014
- **描述**:
  - 输入：目标句/词（题库或自定义）
  - 用户跟读 → 评分 API 返回词级/音素级分数
  - UI：不标准词/句红标；TTS 标准音播放；「跟读」循环
  - 与 `/chat` 分离：`/practice/pronunciation`
- **验收**: 故意读错一个词，UI 标记该词并提供标准音回放。
- **依赖**: UPG-ARCH-010, TTS 已通

### UPG-UX-011 · Hub 与导航更新

- **优先级**: P1
- **类型**: ux
- **来源**: REC-BRAND-010
- **描述**: Hub 增加「词汇」「发音」卡片；「说」指向口语流或标注 Beta；Dashboard 增加词汇待复习。
- **验收**: 首页可见新入口；文案与能力一致。
- **依赖**: UPG-FEAT-012, UPG-FEAT-014/015 至少其一

### UPG-PERF-010 · 查词与评分缓存

- **优先级**: P2
- **类型**: optimization
- **来源**: REC-PERF-010
- **描述**: 词典释义 DB 缓存；发音评分结果短期缓存。
- **验收**: 同一词二次查义无外部 API 调用（日志可证）。
- **依赖**: UPG-FEAT-012

### UPG-SEC-010 · 语音数据隐私

- **优先级**: P2
- **类型**: security
- **来源**: REC-SEC-010
- **描述**: 麦克风授权 UI；默认不存原始音频；隐私说明入 docs。
- **验收**: 设置页可关闭语音功能；文档有 retention 说明。
- **依赖**: UPG-FEAT-014

### UPG-DOC-010 · 需求文档同步

- **优先级**: P1
- **类型**: docs
- **来源**: 本 UPG
- **描述**: 更新 `REQUIREMENTS_AND_DESIGN.md` 词汇/口语/发音章节；README 截图迭代后更新。
- **验收**: 文档含新 API 与路由说明。
- **依赖**: 各版本发布前

---

## 追溯矩阵

| UPG ID | REC 来源 | 用户原话 |
|--------|----------|----------|
| UPG-FEAT-010 | REC-FEAT-010 | 听力无法看原文 |
| UPG-FEAT-011 | REC-FEAT-011 | 写作没有记录 |
| UPG-FEAT-012 | REC-FEAT-012 | 没有单词学习 |
| UPG-UX-010 | REC-UX-010 | 看不懂关键单词 |
| UPG-FEAT-013 | REC-UX-011 | 写作重点单词查询 |
| UPG-FEAT-014 | REC-FEAT-013 | 说：TTS+麦克风+翻译+对话 |
| UPG-FEAT-015 | REC-FEAT-014 | 发音标准度专项 |
| UPG-ARCH-010 | REC-ARCH-011 | （技术前提） |
| UPG-UX-011 | REC-BRAND-010 | 说能力与预期不符 |

---

## 路线图（Gantt 概览）

```
V2.1  ████ 听力原文 + 写作档案
V2.2      ████████ 词汇 MVP + 点词
V2.3              ██████ 口语 STT/TTS
V3.0                    ████████ 发音实验室
```

**与 ITER-dictation**：V3 听写（真人音频、精听）与本包 V3.0 发音可同里程碑发布，共享 TTS/STT 基建。

---

## 市场调研摘要

| 竞品 | 可借鉴 |
|------|--------|
| 扇贝 / 墨墨 | 生词本 + SRS + 例句 |
| 有道 / 欧路 | 即点查词、发音 |
| ELSA Speak | 词级发音分、口型提示 |
| 流利说 | 情景口语 + STT |
| Duolingo | 发音课与跟读循环 |

**差异化**：Iris 将词汇与**现有四技能题目、对话纠错**打通，而非独立背单词 App；发音与 Iris 人格化 TTS 带读结合。

---

## 风险与假设

| 风险 | 缓解 |
|------|------|
| 发音评分 API 贵/不可用 | 先 WER+词典音标启发式 MVP，再接云评分 |
| STT 中文环境延迟 | 流式 STT + 本地 Whisper 容器（类似 Kokoro） |
| 词汇版权 | 优先 Free Dictionary API + LLM 生成例句 |
| 范围膨胀 | 严格分 V2.1→V3.0，P0 必须先过评审 |

---

## 人工评审检查清单

- [ ] P0 范围是否同意（听力原文、写作档案、词汇 MVP）？
- [ ] 词汇是否独立 Hub 入口 vs 仅嵌入点词？
- [ ] 口语：独立 `/practice/speaking` vs 增强 `/chat`？
- [ ] 发音评分：首选供应商（Azure / SpeechSuper / 自研）？
- [ ] V2.1 是否可立即开发（无外部采购）？

**批准后**：创建/更新 `ITER-20260621-learning-loop.md` 状态为 `approved`，再进入开发。
