---
design:
  id: DES-20260619-four-skills-v2
  project: Iris English Teacher
  source_upgrade: UPG-20260619-four-skills-v2
  generated_at: "2026-06-19T18:30:00Z"
briefs:
  - id: DES-001
    sources: [UPG-FEAT-001, UPG-FEAT-006]
    status: pending
  - id: DES-002
    sources: [UPG-FEAT-002]
    status: pending
  - id: DES-003
    sources: [UPG-FEAT-004, UPG-FEAT-005]
    status: pending
  - id: DES-004
    sources: [UPG-OPT-001]
    status: pending
---

# UI 设计汇总 · V2 听说读写与题库

遵循 Iris 品牌（`iris-ui-designer` / `design-tokens.md`）：温暖陪练、非考试机器；主色 iris-600、圆角卡片、Plus Jakarta Sans。

---

## DES-001 · 四维能力练习 Hub

- **来源**: `UPG-FEAT-001`, `UPG-FEAT-006`
- **用户目标**: 快速选择要练的「听/说/读/写」，理解产品全貌；卡片练习形态不变。
- **情感基调**: 有方向感、有成长地图，不像误入单一刷题页。

### 设计简报

**信息层级**: 页标题「今天练什么？」→ 四维能力卡（主）→ 次要入口「题库」「对话」  
**布局**: 移动端单列 2×2 能力卡；桌面同区 + 右侧可选「本周四维进度」摘要  
**能力卡片内容**（每卡）:
- 图标 + 中文名（听/说/读/写）+ 一句价值（如读：「篇章理解，稳步提升」）
- 迷你进度条或 Elo 条（有数据时）
- 状态角标：`可练习` / `即将上线` / `去对话`（说可链 chat）
- 点击 → `/practice/[skill]` 进入现有卡片流

**关键交互**: 卡 hover 微抬升；即将上线卡不可点主 CTA，可展示「预计 V2.x」  
**组件清单**: `SkillHubCard`, `SkillProgressChip`, `ComingSoonBadge`  
**差异化**: 用四色浅底区分维度（听=sky、说=amber、读=emerald、写=violet），避免四卡完全同质

**导航调整**: `AppShell`「练习」仍指向 Hub；子路由不新增顶栏项，避免导航爆炸

---

## DES-002 · 题库检索页

- **来源**: `UPG-FEAT-002`
- **用户目标**: 按题型/考点找到练过的题，一键「再练」。

### 设计简报

**信息层级**: 筛选栏（顶）→ 结果计数 → 题目列表卡  
**布局**: 筛选：Skill 下拉（语法/阅读/…）、考点 `concept_code` 标签 chips、关键词搜索框  
**列表项**: 题干摘要（1 行）、skill 标签、考点、难度、作答日期、「再练」按钮  
**空态**: 「还没有这类题目，去练习页开始吧」+ CTA 到 Hub  
**组件清单**: `LibraryFilters`, `ItemListRow`, `ConceptChip`  
**差异化**: 列表用轻边框卡非表格，与练习卡片视觉家族一致

**路由**: `/library`；Hub 与统计页增加「题库」入口链接

---

## DES-003 · 阅读/听力卡片扩展

- **来源**: `UPG-FEAT-004`, `UPG-FEAT-005`
- **用户目标**: 在统一卡片流里完成读/听，不切换陌生布局。

### 阅读卡

- 上方可滚动 `passage` 区（`max-h-48`、浅底 `stone-50`）
- 下方沿用 `QuestionCard` 选项区
- 进度条仍显示题号/总题数

### 听力卡

- 顶部 `AudioPlayer`：播放/暂停、波形或进度条、可重播 2 次提示
- 题干可为「听问题选答案」短句
- 加载音频时 skeleton + 「加载音频…」

**组件清单**: `PassageBlock`, `AudioPlayerBar`  
**无障碍**: 播放按钮带 `aria-label`；键盘可操作

---

## DES-004 · 出题等待态（异步）

- **来源**: `UPG-OPT-001`
- **用户目标**: 等待 LLM 时知道 Iris 在工作，不焦虑。

### 设计简报

- 全卡占位 skeleton + Iris 头像微动效
- 文案轮播：「Iris 正在为你挑题…」「根据你的水平调整难度…」（≤3 条）
- 超过 30s 显示「稍等，网络较慢」+ 取消按钮
- Hub 点击能力卡后**立即**进入此态（<2s 首屏）

**组件**: 扩展 `LoadingSkeleton` → `PracticeGeneratingState`

---

## 统计页补充（UPG-FEAT-006）

- 四维雷达或四格条：`听/说/读/写` ability 0–1 映射为进度
- 无数据维：虚线框 +「去练习」链到 Hub 对应卡
- 与现有 `StatCard` 并列，不替换总正确率

---

## 交付物清单（人工评审用）

| DES | 页面/组件 | 依赖 UPG |
|-----|-----------|----------|
| DES-001 | `/practice` Hub + SkillHubCard | UPG-FEAT-001 |
| DES-002 | `/library` | UPG-FEAT-002 |
| DES-003 | QuestionCard 扩展 | UPG-FEAT-004, 005 |
| DES-004 | 出题 Loading | UPG-OPT-001 |
