---
design:
  id: DES-20260621-learning-loop
  product: Iris English Teacher
  source_upgrades:
    - UPG-20260621-learning-loop
  scope: 听力原文、写作档案、词汇、口语、发音 — UI/UX 设计简报
  generated_at: "2026-06-21T12:00:00Z"
---

# 设计简报 · 学习闭环 UI（V2.1–V3.0）

**情感基调**：温暖陪练、降低挫败感 — 遇生词不「卡死」，听不懂有原文，说不出口有 Iris 带读。

**全局新增组件**

| 组件 | 用途 |
|------|------|
| `WordPopover` | 点词查义浮层（音标、释义、例句、🔊 TTS、⭐ 收藏） |
| `TranscriptPanel` | 听力/口语对照文本（折叠、句级高亮、同步播放） |
| `MicButton` | 按住说话 / 点击录音，波形动画 |
| `PronunciationScoreBar` | 词级红/黄/绿条 + 分数 |
| `WritingHistoryCard` | 作文摘要 + 分数 + 展开全文 |
| `VocabReviewCard` | Leitner 词汇复习卡（英→中 / 听音选义） |

---

## 1. 听力 · 作答后原文（UPG-FEAT-010）

### 设计简报 · 听力反馈区

**用户目标**：提交答案后对照原文搞懂听不懂的部分，并可点词学习。

**信息层级**：得分/解析 → **「听力原文」折叠块（默认展开）** → 再听按钮 → 相关词汇（可选）

**布局方案**：在现有 `FeedbackPanel` 下方增加 `TranscriptPanel`；与 `AudioPlayer` 联动 — 点击句子从该句时间戳重播（若 metadata 有 `segments`）。

**关键交互**：
- 作答前：题干区仅 `AudioPlayer`，无 transcript 区域
- 提交后：原文淡入动画；句子 hover 显示 🔊；点击句子 seek
- 任意词点击 → `WordPopover`

**差异化**：原文区用 `bg-stone-50 rounded-xl p-4`，左侧细竖线 `border-l-4 border-iris-400`，像「Iris 帮你整理的听写稿」，非冷冰冰日志。

**组件清单**：`TranscriptPanel`, `WordPopover`, 扩展 `FeedbackPanel`

---

## 2. 写作 · 档案与重点词（UPG-FEAT-011 / 013）

### 设计简报 · 写作本

**用户目标**：回顾练过的作文、分数与批改；查本题重点词。

**信息层级**：Library 新增 Tab「写作」→ 卡片列表（日期、题型、分数环）→ 详情（原文 + 批改 + 重点词）

**布局方案**：与语法 Library 一致的双栏：左列表右详情（桌面）；移动单栏栈叠。

**关键交互**：
- 分数用 `emerald/amber/red` 环状 badge（0–100）
- 重点词横向 chip 行，点击 popover
- 「再练一题」CTA 底部固定

**组件清单**：`WritingHistoryCard`, `KeyWordsRow`, Library Tab 扩展

### 设计简报 · 写作反馈重点词

在 `FeedbackPanel` 批改区下方增加 **「本题词汇」** 区块：`grid grid-cols-2 gap-2` 小卡片（词 + 一行释义）。

---

## 3. 词汇模块（UPG-FEAT-012 / UX-010）— **核心**

### 设计简报 · `/vocabulary` 首页

**用户目标**：复习今日生词、浏览生词本、主动查词。

**信息层级**：
1. 今日待复习数（大数字 + 「开始复习」主按钮）
2. 生词本入口（总数）
3. 搜索框（查任意词）

**布局方案**：Hub 新增卡片「词汇 · 今日 N 词待复习」；`/vocabulary` 三 Tab：**复习 | 生词本 | 搜索**

**关键交互**：
- 复习流：全屏卡片（类似语法题），翻转或四选一
- 生词本：列表 + 筛选（来源：阅读/听力/写作/手动）
- 搜索：输入即查，结果页同 `WordPopover` 放大版

**差异化**：卡片背景 subtle gradient `from-iris-50 to-white`；收藏动效 ⭐ scale bounce。

**组件清单**：`VocabReviewCard`, `WordSearch`, `WordbookList`, Hub 卡片

### 设计简报 · 全站点词

**PassageBlock / TranscriptPanel**：英文 token 可点击，`cursor-pointer hover:bg-iris-100 rounded px-0.5`；已收藏词底纹 `underline decoration-amber-400 decoration-dotted`。

---

## 4. 口语练习（UPG-FEAT-014）

### 设计简报 · `/practice/speaking`

**用户目标**：听 Iris 提问 → 开口回答 → 看到转写与中文对照 → 进入纠错对话。

**信息层级**：
1. 情景标题 + Iris 头像
2. **TTS 播放区**（波形 + 字幕英文）
3. **麦克风区**（大圆形 MicButton 居中）
4. 转写结果（英文 + 可选中文灰字）
5. 对话线程（复用 Chat bubble）

**布局方案**：单栏对话流；上半「听」，下半「说+聊」；移动端 Mic 固定底部 safe-area。

**关键交互**：
- 「开始练习」→ TTS 自动播 → 播完 Mic 脉冲动画提示录音
- 录音中：红色脉冲环 + 计时
- STT 完成：转写气泡飞入 → 自动送 Teacher
- 模式切换：设置里「显示中文对照」开关

**差异化**：Iris 头像左侧带读，用户语音气泡右侧带 🎤 图标；避免像语音备忘录 — 保持 chat 温暖圆角。

**组件清单**：`SpeakingSession`, `MicButton`, `TranscriptBubble`, 复用 `ChatThread`

**Hub 文案**：「口语练习 · 和 Iris 开口聊」→ 链到 `/practice/speaking`；`/chat` 保留「文字对话」。

---

## 5. 发音实验室（UPG-FEAT-015）

### 设计简报 · `/practice/pronunciation`

**用户目标**：读给定句/词 → 知道哪里不标准 → 听标准音 → 跟读直到过关。

**信息层级**：
1. 目标文本（大字，词级着色）
2. 录音按钮
3. 评分结果（总分 + 词级条）
4. 「听标准发音」「再试一次」

**布局方案**：居中聚焦单任务；类似 Duolingo 发音课 — 一屏一件事。

**关键交互**：
- 评分前：目标句 `text-2xl font-medium`
- 评分后：低分词 `text-red-600 underline-wavy`；高分 `text-emerald-600`
- 点击红词 → TTS 播放该词 + 可选 IPA
- 「跟读模式」：TTS 播一句 → 用户读 → 自动评分 → 循环

**组件清单**：`PronunciationScoreBar`, `TargetSentence`, `ReadAlongControls`

**色彩**：分数环 0–59 red / 60–79 amber / 80+ emerald

---

## 6. Dashboard / Hub 更新（UPG-UX-011）

**Hub 卡片网格**（建议 2×3 或 可滚动）：

| 卡片 | 路由 | 徽章 |
|------|------|------|
| 词汇 | `/vocabulary` | 待复习 N |
| 发音 | `/practice/pronunciation` | NEW |
| 说 | `/practice/speaking` | 更新文案 |

**Dashboard 新增**：「词汇复习」小 widget，与语法复习并列。

---

## 7. 响应式与无障碍

- `WordPopover`：键盘 Esc 关闭；focus trap
- `MicButton`：`aria-label="按住说话"`；无麦克风时禁用 + 说明
- 发音/口语页：录音状态 `aria-live="polite"`

---

## 8. 实施顺序（设计 → 开发）

1. `WordPopover` + `TranscriptPanel`（听力 V2.1）
2. `WritingHistoryCard` + Library Tab
3. `/vocabulary` 全套 + PassageBlock 点词
4. `/practice/speaking` + MicButton
5. `/practice/pronunciation` + 评分 UI

**Figma 非必须**；以上简报足够驱动 Tailwind 实现，组件命名与代码对齐。
