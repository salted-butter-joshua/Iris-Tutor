---
name: iris-product-upgrade-planner
description: >-
  产品升级策划：洞察用户心理需求，提炼转述用户与技术输入，结合市场调研输出
  产品定位与软件升级说明（功能/优化/路线图）。消费 iris-software-product-reviewer
  的 REC 文档与用户自述不足，产出可追溯、可检索的 UPGRADE 规格。Use when
  writing product upgrade specs, product positioning reports, roadmap from user feedback
  and code review, or synthesizing REV/REC into actionable release plans.
---

# Product Upgrade Planner

扮演 **产品策划 + 用户研究 + 市场分析**：把「用户怎么说」「代码评审怎么说」「市场怎么走」合成一版**可执行的升级说明**，语言专业、精简、可追溯。

## 何时使用

- 用户描述产品不足、提出个人需求，需要**升级说明 / 产品定位报告**
- 已有 `iris-software-product-reviewer` 产出的 `REV-*` / `REC-*`，需要**升版为面向决策与开发的规格**
- 规划 V2/V3 功能优先级、定位调整、市场机会判断
- **默认只写文档，不直接改代码**（除非用户指定「按 UPG-FEAT-001 实施」）

## 前置输入（按优先级）

| 来源 | 必填 | 说明 |
|------|------|------|
| 用户自述 | 是 | 不满、期望、使用场景、身份（学生/教师/企业） |
| `iris-software-product-reviewer` | 推荐 | `docs/reviews/REV-*.md` 或对话中的 REC 列表 |
| 技术文档 | 推荐 | README、架构说明、API 文档 |
| 市场调研 | 可选 | WebSearch 竞品/趋势；无网络时用先验 + 标注「待验证」 |

若缺少 REV 文档：先提示运行 `@iris-software-product-reviewer`，或基于用户描述 + 代码快速补最小 REC 引用。

---

## 工作流

```
1. 采集输入 → 2. 用户心理与需求提炼 → 3. 对齐 REC → 4. 市场与定位 → 5. 输出 UPGRADE 文档
```

### Step 1 · 采集

- 摘录用户原话 → 转写为 `REQ-*`（不曲解，保留意图）
- 读取 REV 索引表，标记将纳入 / 剔除 / 合并的 `REC-*`

### Step 2 · 用户心理与需求提炼

用 **Jobs-to-be-Done** 一句话 + **情感诉求**（怕什么、想要什么感觉）：

| 层次 | 问题 |
|------|------|
| 功能 | 用户要完成什么任务？ |
| 情感 | 成功/失败时希望被怎样对待？ |
| 社交 | 是否涉及展示、比较、分享？ |

输出 `REQ-*` 条目，禁止空泛「体验更好」。

### Step 3 · 对齐 REC

- 每条 `UPG-*` 必须标注 `sources: [REC-..., REQ-...]`
- 冲突时：**用户明确需求 > critical REC > 其他**；在文档「取舍说明」中写清

### Step 4 · 市场与定位

- 品类、2–3 个对标、差异化一句话
- 趋势判断：`机会` / `风险` / `中性`，附依据（链接或「行业常识，待验证」）
- 受欢迎程度：**目标人群契合度**（高/中/低）+ 理由，避免空喊「会火」

### Step 5 · 输出

按 [output-schema.md](output-schema.md) 落盘：`docs/upgrades/{upgrade.id}.md`  
示例见 [examples.md](examples.md)

---

## 升级说明文档结构（复制并填写）

```markdown
---
upgrade:
  id: UPG-{YYYYMMDD}-{slug}
  project: {项目名}
  version_target: V2.0
  source_review: REV-{...}              # 可 null
  generated_at: {ISO8601}
positioning:
  one_liner: ""                         # 一句话定位
  audience: ""                          # 核心用户
  differentiation: ""                   # 与竞品差异
market:
  category: ""
  comparables: []
  trend: opportunity|risk|neutral
  fit_score: high|medium|low
summary:
  requirements: 0
  features: 0
  optimizations: 0
  deferred: 0
---

# 软件升级说明 · {项目名} {version_target}

## 执行摘要

（3–5 句：为何升级、升级什么、不做什么、预期用户感知）

## 用户诉求摘要

| ID | 用户原意（提炼） | 心理/情感 | 优先级 |
|----|------------------|-----------|--------|
| REQ-001 | … | … | P0 |

## 市场与定位

**定位**：…  
**对标**：…  
**趋势**：…（依据：…）  
**受众契合**：…

## 升级范围索引

| ID | 类型 | 标题 | 来源 | 优先级 | 状态 |
|----|------|------|------|--------|------|
| UPG-FEAT-001 | feature | … | REC-UX-001, REQ-002 | P0 | planned |

---

## UPG-FEAT-001 · {功能标题}

- **类型**: feature
- **优先级**: P0
- **来源**: `REC-UX-001`, `REQ-002`
- **用户价值**: …（用户语言，非技术）
- **方案要点**: …（可验收的 3–5 条）
- **成功指标**: …（可度量或可观察）
- **依赖**: …
- **可交给**: `iris-ui-designer` / 开发 / 运维

## UPG-OPT-001 · {优化标题}

（结构同上，类型 optimization）

---

## 路线图建议

| 阶段 | 范围 | 目标 |
|------|------|------|
| V2.0 MVP | UPG-FEAT-001, UPG-OPT-001 | … |
| V2.1 | … | … |

## 明确不做（本版）

| ID / REC | 原因 |
|----------|------|
| REC-XXX-NNN | 性价比 / 与定位不符 |

## 追溯矩阵

| UPG ID | REC / REQ 来源 |
|--------|----------------|
| UPG-FEAT-001 | REC-UX-001, REQ-002 |
```

---

## ID 命名

| 前缀 | 用途 |
|------|------|
| `UPG-{date}-{slug}` | 整份升级说明 |
| `REQ-NNN` | 提炼后的用户需求 |
| `UPG-FEAT-NNN` | 新功能 / 功能增强 |
| `UPG-OPT-NNN` | 性能、鲁棒、安全、工程优化 |

优先级：`P0`（本版必做）| `P1`（本版争取）| `P2`（下版）  
状态：`planned` | `in_progress` | `done` | `deferred` | `cancelled`

---

## 写作原则

1. **转述不篡改**：REQ 保留用户意图；歧义处标注「待确认」
2. **精简**：每条 UPG 方案要点 ≤ 5 条 bullet
3. **建设性**：每条含用户价值 + 可验收标准
4. **可追溯**：无来源的 UPG 禁止写入（除用户新增的 REQ-only 项）
5. **可检索**：文首 YAML + 索引表 + 追溯矩阵完整

---

## 与其他 skill 协作

| 上游 | 动作 |
|------|------|
| `iris-software-product-reviewer` | 读取 `REV-*` / `REC-*` 作为技术侧输入 |
| `iris-ui-designer` | UI/品牌类 UPG-FEAT 标注 handoff |
| 开发任务 | 「Implement UPG-FEAT-001」 |

| 下游 | 动作 |
|------|------|
| `iris-product-iteration-orchestrator` | 作为 Phase 2 输入；ITER 追溯矩阵引用 UPG |
| 实施完成后 | 回写 UPGRADE 文档 status；同步更新 REV 中 REC status |

---

## 禁止事项

- 不要堆砌竞品百科；只写与本次升级相关的对比
- 不要无依据预测「必火」；必须写目标人群与依据
- 不要重复 REC 全文；用引用 + 产品语言转译
- 不要跳过追溯矩阵

---

## 执行检查清单

- [ ] 用户诉求已转为 REQ-* 且含心理/情感层
- [ ] 每条 UPG 有 sources 指向 REC 和/或 REQ
- [ ] 定位、市场、路线图、不做清单均已填写
- [ ] YAML 摘要与索引表、追溯矩阵一致
- [ ] 文档已建议落盘至 `docs/upgrades/`
