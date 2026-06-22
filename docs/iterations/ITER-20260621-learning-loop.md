---
iteration:
  id: ITER-20260621-learning-loop
  title: 学习闭环 — 词汇 / 口语 / 发音 / 听力原文 / 写作档案
  status: in_progress
  versions:
    - V2.1
    - V2.2
    - V2.3
    - V3.0
  documents:
    review: docs/reviews/REV-20260621-learning-loop.md
    upgrade: docs/upgrades/UPG-20260621-learning-loop.md
    design: docs/design/DES-20260621-learning-loop.md
  related:
    - ITER-20260619-four-skills
    - ITER-20260621-dictation
  created_at: "2026-06-21"
---

# ITER-20260621-learning-loop

**状态**：`pending_review` — 需人工批准后方可开发。

---

## 背景

用户反馈 V2 四技能 MVP 在真实学习场景中存在五条断裂：

1. **听**：只能播放，看不到原文，听不懂时无法学习  
2. **写**：练习感觉「没记录」；缺重点词查询  
3. **词**：无单词学习 — **最大痛点**，读/听/说均受阻  
4. **说**：仅英文打字聊天，缺 TTS 引导、麦克风、翻译、口语对话流  
5. **音**：无发音标准度专项 — 需标错词句、矫正、TTS 带读  

---

## 文档包

| 阶段 | 文档 | 说明 |
|------|------|------|
| Phase 1 评审 | [REV-20260621-learning-loop](../reviews/REV-20260621-learning-loop.md) | 14 条 REC，6 high |
| Phase 2 升级 | [UPG-20260621-learning-loop](../upgrades/UPG-20260621-learning-loop.md) | 12 条 UPG，5×P0 |
| Phase 3 设计 | [DES-20260621-learning-loop](../design/DES-20260621-learning-loop.md) | 5 大界面 + 6 组件 |

---

## 版本范围

### V2.1 — 快修（P0，可立即开工）

- [x] UPG-FEAT-010 听力提交后展示 transcript + TranscriptPanel  
- [x] UPG-FEAT-011 写作 stats + 写作本 / Library Tab  
- [x] UPG-DOC-010 文档同步（V2.1–V3.0 STT/口语/发音）  

**估时**：1–2 周  
**外部依赖**：无  

### V2.2 — 词汇 MVP（P0，核心）

- [x] UPG-FEAT-012 查词 API + 生词本 + SRS 复习 + `/vocabulary`  
- [x] UPG-UX-010 PassageBlock / 听力 transcript 点词  
- [x] UPG-FEAT-013 写作批改 key_words  
- [x] UPG-UX-011 Hub 词汇卡片 + Dashboard widget  

**估时**：2–4 周  
**外部依赖**：Free Dictionary API 或 LLM 释义  

### V2.3 — 口语管线（P1）

- [x] UPG-ARCH-010 STT Provider（Voicebox → Whisper HTTP → 浏览器 Web Speech）
- [x] UPG-FEAT-014 `/practice/speaking` TTS → Mic → STT → Chat + **转述**开关
- [x] UPG-SEC-010 麦克风隐私文案（`/settings`）

**估时**：2–3 周  
**外部依赖**：STT 服务（Voicebox / Whisper / Web Speech 降级）  

### V3.0 — 发音实验室（P1）

- [x] UPG-FEAT-015 `/practice/pronunciation` 评分 + 标错 + 带读
- [x] UPG-PERF-010 `speech_cache` 评分缓存
- [x] UPG-DOC-010 部署文档 STT/Echoic 说明 + 截图清单更新

**估时**：3–4 周  
**外部依赖**：Echoic（可选）或启发式 STT 对齐 MVP  

---

## 与相邻迭代关系

| 迭代 | 关系 |
|------|------|
| [ITER-20260619-four-skills](./ITER-20260619-four-skills.md) | 基线：四技能 Hub 已 approved |
| [ITER-20260621-dictation](./ITER-20260621-dictation.md) | 互补：听写精听 vs 本包「原文+词汇+说+音」；共享 TTS/STT |

**建议**：V2.1/V2.2 与本迭代并行 dictation 的文档评审；V3.0 可与 dictation 实现合并里程碑。

---

## 人工决策项（批准前请确认）

1. **词汇入口**：独立 Hub「词汇」 vs 仅嵌入点词？（UPG 推荐：独立 + 嵌入）  
2. **口语路由**：新建 `/practice/speaking` vs 增强 `/chat`？（UPG 推荐：新建 + chat 保留文字）  
3. **发音评分供应商**：Azure / SpeechSuper / 自研 MVP？  
4. **V2.1 是否先行开发**：不依赖词汇与 STT，可本周启动  

---

## 批准方式

将本文 frontmatter `status` 改为 `approved`，并在下方签字：

| 角色 | 姓名 | 日期 | 签字 |
|------|------|------|------|
| 产品 | | | ☐ |
| 技术 | | | ☐ |

---

## 批准后开发顺序

```
V2.1 → V2.2 → V2.3 → V3.0
         ↑
    WordPopover 先行（V2.1 末可预埋接口）
```

**禁止**：在 `status: pending_review` 期间编写业务代码（orchestrator 规则）。

---

## REQ 快速索引

| REQ | UPG | 用户原话 |
|-----|-----|----------|
| 听力原文 | UPG-FEAT-010 | 只能播放，无法看原文 |
| 写作记录 | UPG-FEAT-011 | 写作练习没有记录 |
| 重点词 | UPG-FEAT-013 | 写作重点单词查询 |
| 单词学习 | UPG-FEAT-012 | 没有单词学习功能 |
| 口语流 | UPG-FEAT-014 | TTS+麦克风+翻译+对话 |
| 发音专项 | UPG-FEAT-015 | 发音标准度、矫正、带读 |
