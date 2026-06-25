---
review:
  id: REV-20260621-learning-loop
  project: Iris English Teacher
  scope: 听力原文、写作记录、词汇学习、口语 TTS/ASR、发音纠音 — 用户反馈驱动的学习闭环缺口
  base_ref: main / V2 四技能 MVP
  generated_at: "2026-06-21T12:00:00Z"
summary:
  total: 14
  by_priority:
    critical: 0
    high: 6
    medium: 6
    low: 2
  by_category:
    functionality: 7
    ux: 4
    architecture: 2
    performance: 1
---

# 评审摘要 · Iris 学习闭环缺口（听力/写作/词汇/口语/发音）

**结论**：四技能 Hub 已成型，但**「听不懂词 → 查词 → 记住 → 说出来 → 读标准音」** 这条主学习链在代码层多处断裂。听力刻意隐藏原文、写作统计与题库对主观题不友好、词汇能力完全缺失；「说」仍等同纯文本聊天，无麦克风与 TTS 引导；发音纠音模块不存在。优先补 **词汇 MVP + 听力/写作体验修复**，再投入 **口语 ASR 与发音实验室**（依赖第三方 STT/TTS/评分 API 或本地服务）。

---

## 索引

| ID | 优先级 | 分类 | 标题 |
|----|--------|------|------|
| REC-FEAT-010 | high | functionality | 听力作答后无法查看原文 |
| REC-FEAT-011 | high | functionality | 写作练习未计入统计且历史难回溯 |
| REC-FEAT-012 | critical→high | functionality | 无词汇学习与查词能力 |
| REC-FEAT-013 | high | functionality | 「说」缺 TTS 引导与麦克风 ASR |
| REC-FEAT-014 | high | functionality | 无发音标准度专项练习 |
| REC-UX-010 | medium | ux | 阅读/听力材料生词无法即点即查 |
| REC-UX-011 | medium | ux | 写作批改后缺重点词释义入口 |
| REC-ARCH-010 | medium | architecture | 无 Word/Vocabulary 领域模型与 Store 接口 |
| REC-ARCH-011 | medium | architecture | 口语/发音需 STT+评分 Provider 抽象 |
| REC-DATA-010 | medium | functionality | 题库 list_items 依赖 attempts 但未展示主观作答全文 |
| REC-PERF-010 | low | performance | 查词/发音若走 LLM 需缓存与限流 |
| REC-SEC-010 | low | security | 麦克风音频上传需 consent 与 retention 策略 |
| REC-UX-012 | medium | ux | 听力防剧透与「学后看原文」需分阶段 UX |
| REC-BRAND-010 | medium | brand | Hub「说」卡片承诺与 /chat 实际能力不一致 |

---

## REC-FEAT-010 · 听力作答后无法查看原文

- **分类**: functionality
- **优先级**: high
- **标签**: `#listening` `#transcript` `#anti-spoil`
- **现状**: `practice.py` 的 `_question_out` 在有 `audio` 时**不下发** `transcript`（防剧透）；`FeedbackPanel` 也未在解析区展示听力原文。用户只能播放录音，听不懂时无法对照文本学习。
- **建议**: 作答提交后在 `GradeOut` / 反馈区返回 `transcript`（及可选逐句时间戳）；练习进行中仍隐藏。支持「展开原文」折叠块 + 「再听一遍」联动。
- **收益**: 兼顾防作弊与学习需求，解决「只能听、看不懂」痛点。
- **关联**: `tutor/api/routes/practice.py`, `web/src/components/FeedbackPanel.tsx`, `docs/listening.md`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-011 · 写作练习未计入统计且历史难回溯

- **分类**: functionality
- **优先级**: high
- **标签**: `#writing` `#stats` `#library`
- **现状**: `engine.stats()` 仅统计 `is_correct is not None` 的 attempt，**写作（is_correct=None）不计入 answered/accuracy**。`list_items` 虽 JOIN attempts，但 library UI 只展示题干摘要，**不展示学生作文全文、分数、批改建议**；用户感知为「练了但没记录」。
- **建议**: 统计增加 `subjective_answered` / `writing_avg_score`；题库与新增「写作本」列表展示 attempt.answer + score + comment；attempt 表已存 answer，主要补查询 API 与前端。
- **收益**: 写作闭环可回顾、可复习，与语法/阅读体验对齐。
- **关联**: `tutor/engine.py`, `tutor/store_pg.py`, `web/src/app/library/page.tsx`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-012 · 无词汇学习与查词能力

- **分类**: functionality
- **优先级**: high
- **标签**: `#vocabulary` `#wordbook` `#srs`
- **现状**: 代码库无 `Word`/`Vocabulary` 模型、无查词 API、无生词本 UI。阅读 `PassageBlock`、听力 transcript、写作题干中的生词无法学习；与 README「四维陪练」相比，**词汇是最大能力缺口**。
- **建议**: 新增词汇子系统：查词（词典 API 或 LLM 释义缓存）、生词本、SRS 复习（复用 Leitner）、从阅读/听力/写作一键收藏；Hub 增加「词汇」入口或嵌入各题型「点词查义」。
- **收益**: 打通「看不懂/听不懂词」的根因，显著提升留存与学习效果。
- **关联**: 全新 `tutor/vocab/`、`web/src/app/vocabulary/`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-013 · 「说」缺 TTS 引导与麦克风 ASR

- **分类**: functionality
- **优先级**: high
- **标签**: `#speaking` `#asr` `#tts` `#chat`
- **现状**: Hub「说」跳转 `/chat`，仅**文本输入**；无「开始」后 TTS 播放 Iris 开场/提示，无麦克风采集、无 STT、无「我说的话 → 翻译/转写 → 再进入对话」。与用户对「说」的预期（开口练）不符。
- **建议**: 新增 `/practice/speaking` 或增强 chat：流程为 **TTS 播题/情景 → 用户按住说话 → STT 转写（可选显示中文对照）→ 送入现有 Teacher 对话链**。STT/TTS 走 Provider 抽象（MiniMax / Whisper / 浏览器 Web Speech 降级）。
- **收益**: 「说」从打字聊天升级为真实口语练习入口。
- **关联**: `web/src/app/chat/page.tsx`, `tutor/teacher.py`, `tutor/tts/`
- **可交给**: iris-product-upgrade-planner

## REC-FEAT-014 · 无发音标准度专项练习

- **分类**: functionality
- **优先级**: high
- **标签**: `#pronunciation` `#scoring` `#read-along`
- **现状**: 无音素级评分、无「哪些词/句不标准」标记、无标准发音示范与跟读（shadowing）。对话纠错仅语法/用词（recast），**不评发音**。
- **建议**: 新增「发音练习」模块：用户朗读给定句/词 → ASR+对齐（如 Azure Pronunciation Assessment / SpeechSuper / 自研 WER+音素）→ 词/句级红绿标记 + TTS 标准音 + 跟读回放对比。与 `/chat` 分离，避免混淆。
- **收益**: 满足「练标准度、带读矫正」的明确需求；对标 ELSA / 流利说发音课。
- **关联**: 新 `SpeakingPlugin` 或 `PronunciationPlugin`
- **可交给**: iris-product-upgrade-planner

## REC-UX-010 · 阅读/听力材料生词无法即点即查

- **分类**: ux
- **优先级**: medium
- **标签**: `#lookup` `#reading` `#listening`
- **现状**: `PassageBlock`、听力材料均为纯文本，无点选查词、无高亮生词。
- **建议**: 可点击单词弹出 `WordPopover`（释义、音标、例句、加入生词本）；阅读/听力作答后 transcript 同样支持。
- **收益**: 降低阅读/听力挫败感，无需离开页面查外部词典。
- **关联**: `web/src/components/PassageBlock.tsx`, `AudioPlayer.tsx`
- **可交给**: iris-ui-designer

## REC-UX-011 · 写作批改后缺重点词释义入口

- **分类**: ux
- **优先级**: medium
- **标签**: `#writing` `#vocabulary`
- **现状**: 写作反馈仅展示 LLM 句子级修改建议，无「本题建议用词」「关键词释义」。
- **建议**: 批改 JSON 增加 `key_words[]`（词、释义、例句）；反馈区可展开查词；可一键加入生词本。
- **收益**: 写作同时积累词汇，符合「重点单词查询」诉求。
- **关联**: `tutor/plugins/writing.py`, `FeedbackPanel.tsx`
- **可交给**: iris-product-upgrade-planner

## REC-ARCH-010 · 无 Word/Vocabulary 领域模型

- **分类**: architecture
- **优先级**: medium
- **标签**: `#vocabulary` `#contracts`
- **现状**: `contracts.py` / `interfaces.py` 无词汇相关 Protocol；无法替换词典源或 SRS 实现。
- **建议**: 增加 `WordEntry`、`UserWord`、`VocabularyService` Protocol；Store 表 `user_words(word, context, box, next_review)`。
- **收益**: 词汇能力与现有插件/SRS 架构一致，可测试、可扩展。
- **关联**: `tutor/contracts.py`, `tutor/interfaces.py`
- **可交给**: development

## REC-ARCH-011 · 口语/发音需 STT+评分 Provider 抽象

- **分类**: architecture
- **优先级**: medium
- **标签**: `#asr` `#pronunciation` `#provider`
- **现状**: 仅有 TTS Provider（MiniMax/Kokoro）；无 STT、无发音评分接缝。
- **建议**: 对称设计 `STTService`、`PronunciationScorer` Protocol；与 TTS 相同三层降级（云 → 本地 Whisper → 浏览器）。
- **收益**: 换供应商不改业务；与 LLM/TTS 设计铁律一致。
- **关联**: `tutor/tts/`, 新 `tutor/speech/`
- **可交给**: development

## REC-DATA-010 · 题库未展示主观作答全文

- **分类**: functionality
- **优先级**: medium
- **标签**: `#library` `#writing`
- **现状**: `GET /api/items` 返回 item 元数据，不含最近一次 `attempt.answer`（作文正文）。
- **建议**: list 接口可选 `include_last_attempt=true`；写作筛选时返回 score、comment 摘要。
- **收益**: 题库真正成为「练过的题」档案。
- **关联**: `tutor/api/routes/items.py`
- **可交给**: development

## REC-PERF-010 · 查词/发音 API 需缓存

- **分类**: performance
- **优先级**: low
- **标签**: `#cache` `#vocabulary`
- **现状**: 无查词缓存设计。
- **建议**: 词形 lemma 为 key Redis/DB 缓存释义；发音评分结果按 audio hash 短期缓存。
- **收益**: 控制 LLM/云 API 成本与延迟。
- **关联**: `tutor/config.py`, Redis
- **可交给**: development

## REC-SEC-010 · 麦克风音频隐私

- **分类**: security
- **优先级**: low
- **标签**: `#privacy` `#microphone`
- **现状**: 无语音上传与留存策略。
- **建议**: 前端明确授权文案；服务端默认不持久化原始音频（仅存转写文本）；若存盘需 TTL 与用户删除入口。
- **收益**: 合规与用户信任。
- **关联**: 新 speaking/pronunciation 路由
- **可交给**: development

## REC-UX-012 · 听力防剧透与学后看原文需分阶段

- **分类**: ux
- **优先级**: medium
- **标签**: `#listening` `#ux`
- **现状**: 全有或无 transcript 策略；用户反馈需要「做完再看原文」而非练习中偷看。
- **建议**: 三态：`hidden`（作答前）→ `revealed`（提交后反馈区）→ 可选「对照再听」模式（高亮当前句）。
- **收益**: 平衡测评有效性与学习友好。
- **关联**: `docs/listening.md`, `FeedbackPanel`
- **可交给**: iris-ui-designer

## REC-BRAND-010 · Hub「说」承诺与实现不一致

- **分类**: brand
- **优先级**: medium
- **标签**: `#speaking` `#hub`
- **现状**: Hub 卡片写「和 Iris 对话，即时纠错」，实际为英文**打字**聊天。
- **建议**: 短期改文案为「文字对话」直至口语 MVP 上线；或尽快交付 REC-FEAT-013。
- **收益**: 避免期望落差导致差评。
- **关联**: `web/src/lib/skills.ts`
- **可交给**: iris-product-upgrade-planner

---

## 优先实施建议（评审视角）

1. **V2.1 快修**：REC-FEAT-010、REC-FEAT-011、REC-DATA-010（1–2 周）
2. **V2.2 词汇 MVP**：REC-FEAT-012、REC-UX-010、REC-ARCH-010（核心，2–4 周）
3. **V2.3 口语管线**：REC-FEAT-013、REC-ARCH-011（2–3 周）
4. **V3.0 发音实验室**：REC-FEAT-014（与 ITER-dictation 可并行，3–4 周）

与既有 [ITER-20260621-dictation](../iterations/ITER-20260621-dictation.md) 关系：听写精听补「听」的深度；本迭代补「词 + 说 + 音」——互补不重复。
