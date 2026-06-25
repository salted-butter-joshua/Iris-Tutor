---
name: iris-product-iteration-orchestrator
description: >-
  产品迭代编排：串联 iris-software-product-reviewer、iris-product-upgrade-planner、
  iris-ui-designer，从用户反馈到技术评审、升级规格、UI 设计简报，产出可追溯
  的人工评审包。Use when user wants end-to-end software iteration, upgrade pipeline,
  or connecting review → upgrade spec → UI design in one workflow.
---

# Product Iteration Orchestrator

扮演 **迭代流程编排者**：打通评审、策划、设计三类 skill，把用户口述变成**一套可追溯、待人工批准**的文档包。**本 skill 只编排与汇总，默认不写业务代码。**

## 何时使用

- 用户描述现有产品体验/不足 + 新需求，希望**整体迭代升级**
- 需要一次跑通：技术评审 → 产品升级说明 → UI 设计 → **人工总审**
- 用户说「打通」「串联」「整体升级」「从评审到设计一条龙」

## 参与 skill（按顺序强制调用）

| 阶段 | Skill | 产出 ID | 落盘路径 |
|------|-------|---------|----------|
| 0 采集 | （本 skill） | `REQ-*` | 写入迭代包 |
| 1 技术评审 | `iris-software-product-reviewer` | `REV-*`, `REC-*` | `docs/reviews/` |
| 2 升级策划 | `iris-product-upgrade-planner` | `UPG-*`, `REQ-*` | `docs/upgrades/` |
| 3 UI 设计 | `iris-ui-designer` | `DES-*` | `docs/design/` |
| 4 汇总 | （本 skill） | `ITER-*` | `docs/iterations/` |

> 用户若写 `isis-ui-designer`，统一使用 **`iris-ui-designer`**。

---

## 端到端工作流

```
用户输入（体验 + 需求）
    ↓
[Phase 0] 采集并结构化 REQ-*
    ↓
[Phase 1] @iris-software-product-reviewer → REV / REC
    ↓
[Phase 2] @iris-product-upgrade-planner（输入：REQ + REV）→ UPG
    ↓
[Phase 3] @iris-ui-designer（输入：UPG 中 UI/UX/品牌项）→ DES
    ↓
[Phase 4] 生成 ITER 人工评审包 → 停步，等人工批准
```

**禁止**跳过 Phase 1–3 直接写代码或改 UI。  
**禁止**在无 `ITER-*` 汇总前宣布「迭代完成」。

各 phase 细则见 [pipeline-phases.md](pipeline-phases.md)。  
文档 schema 见 [output-schema.md](output-schema.md)。

---

## Phase 0 · 用户输入采集（本 skill 执行）

从用户消息提取并写入迭代包：

| 字段 | 说明 |
|------|------|
| 体验反馈 | 原话摘要 |
| 痛点 | 具体场景 |
| 新需求 | 期望能力 |
| 约束 | 时间、平台、不做的事 |
| 身份/场景 | 谁在用、怎么用 |

转为 `REQ-*` 初稿（Phase 2 可合并 refine）。

---

## Phase 1 · 技术评审

1. **读取并遵循** [.cursor/skills/iris-software-product-reviewer/SKILL.md](../iris-software-product-reviewer/SKILL.md)
2. 评审范围：README 所述产品 + 用户点名的模块；默认全栈（`tutor/`、`web/`、部署脚本）
3. 产出 `docs/reviews/REV-{YYYYMMDD}-{slug}.md`，含 REC 索引
4. 在迭代日志记录：`phase1_review: REV-...`

---

## Phase 2 · 产品升级说明

1. **读取并遵循** [.cursor/skills/iris-product-upgrade-planner/SKILL.md](../iris-product-upgrade-planner/SKILL.md)
2. 输入：Phase 0 的 `REQ-*` + Phase 1 的 `REV-*` / `REC-*`
3. 产出 `docs/upgrades/UPG-{YYYYMMDD}-{slug}.md`
4. YAML 中 `source_review` 必须指向 Phase 1 的 REV ID
5. 标记需 UI 的条目：`handoff: iris-ui-designer`

---

## Phase 3 · UI 设计

1. **读取并遵循** [.cursor/skills/iris-ui-designer/SKILL.md](../iris-ui-designer/SKILL.md)
2. 仅针对 UPG 中 `handoff: iris-ui-designer` 或 type=feature 且涉 UI 的 `UPG-FEAT-*`
3. 每个 UPG 产出一份 `DES-{NNN}` 设计简报（可合并同一页面）
4. 汇总为 `docs/design/DES-{YYYYMMDD}-{slug}.md`
5. 每条 DES 必须 `sources: [UPG-FEAT-xxx]`

**禁止**在本 phase 写 React/Next 代码；只出设计简报。

---

## Phase 4 · 人工评审包（ITER）

产出 **`docs/iterations/ITER-{YYYYMMDD}-{slug}.md`**，供人工总审。结构：

```markdown
---
iteration:
  id: ITER-{YYYYMMDD}-{slug}
  project: {项目名}
  version_target: V2.0
  generated_at: {ISO8601}
  status: pending_human_review
artifacts:
  review: REV-...
  upgrade: UPG-...
  design: DES-...
  requirements: [REQ-001, ...]
gates:
  phase1_review: pending|approved|rejected
  phase2_upgrade: pending|approved|rejected
  phase3_design: pending|approved|rejected
  implementation: blocked
---

# 迭代评审包 · {项目名}

## 用户原始诉求

（Phase 0 摘录）

## 执行摘要

（5 句内：改什么、为何改、优先级、风险、下一步）

## artifact 索引

| 类型 | ID | 路径 | 状态 |
|------|-----|------|------|
| 评审 | REV-... | docs/reviews/... | pending |
| 升级 | UPG-... | docs/upgrades/... | pending |
| 设计 | DES-... | docs/design/... | pending |

## 端到端追溯矩阵

| REQ | REC | UPG | DES | 人工批注 |
|-----|-----|-----|-----|----------|
| REQ-001 | REC-UX-001 | UPG-FEAT-001 | DES-001 | |

## 人工评审清单

- [ ] 技术 REC 是否准确、优先级是否合理
- [ ] UPG 范围是否与用户诉求一致
- [ ] 明确「不做」是否可接受
- [ ] UI 设计是否符合品牌与需求
- [ ] 批准后再执行：`Implement UPG-FEAT-001` 等

## 批准后的下一步

1. 人工将 ITER 中各 gate 改为 `approved`
2. 按 UPG-ID 分任务开发；UI 类先对照 DES
3. 完成后回写 REC/UPG status 为 `done`
```

**迭代结束条件**：`ITER.status` 为 `approved` 且人工明确允许实施——否则仅交付文档包。

---

## 用户调用示例

```
@iris-product-iteration-orchestrator

【体验】练习启动要等很久，像卡死了
【需求】希望更像 Iris 学姐聊天，增加学习 streak
【约束】V2 先做 Web，不做移动端
请跑完整迭代流程，输出人工评审包，不要写代码
```

---

## 冲突与取舍

| 情况 | 规则 |
|------|------|
| 用户需求 vs REC 冲突 | UPG「取舍说明」中写清；用户 explicit 优先 |
| 无 UI 变更 | Phase 3 产出 `DES-000-skipped.md` 并注明原因 |
| REV 已存在且未过期 | 可复用，ITER 中标注 `source_review`；缺项补 REC |
| 用户要求跳过某 phase | 仅在用户**明确**跳过；ITER 对应 gate 标 `waived` |

---

## 禁止事项

- 不要合并 phase 输出为一大段无 ID  prose
- 不要跳过追溯矩阵
- 不要在 ITER `pending_human_review` 时自动改代码
- 不要替人工填写 `approved`

---

## 执行检查清单

- [ ] Phase 0 REQ 已从用户输入提取
- [ ] Phase 1 REV 已落盘且含 REC 索引
- [ ] Phase 2 UPG 已链接 REV + REQ
- [ ] Phase 3 DES 已链接 UPG-FEAT（或 documented skip）
- [ ] Phase 4 ITER 含 artifact 索引 + 追溯矩阵 + 人工清单
- [ ] 全部路径使用正斜杠、文档 ID 可 grep
