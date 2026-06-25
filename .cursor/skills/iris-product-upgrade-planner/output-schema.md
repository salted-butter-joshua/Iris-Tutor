# 升级说明 Schema

供 `iris-product-upgrade-planner` 产出；与 `iris-software-product-reviewer` 的 REC 体系衔接。

## 1. 文档级 YAML

```yaml
upgrade:
  id: UPG-20260619-iris-v2
  project: Iris English Teacher
  version_target: V2.0
  source_review: REV-20260619-english-teacher   # null 若无评审文档
  generated_at: "2026-06-19T14:00:00Z"

positioning:
  one_liner: "温暖的 AI 英语陪练，不是刷题工厂"
  audience: "中文母语 B1–B2 自学者"
  differentiation: "自然纠错对话 + 自适应难度 + 轻量 SRS"

market:
  category: "AI 语言学习 / EdTech"
  comparables: ["Duolingo", "Speak", "流利说"]
  trend: opportunity
  trend_note: "口语+AI 对话需求上升；需差异化避免通用 chat 同质化"
  fit_score: medium

summary:
  requirements: 4
  features: 5
  optimizations: 3
  deferred: 2

requirements:
  - id: REQ-001
    priority: P0
    emotion: "怕像考试，希望被鼓励"
    distilled: "练习过程要有正向反馈，不要冷冰冰判对错"

items:
  - id: UPG-FEAT-001
    type: feature
    priority: P0
    status: planned
    title: "练习加载异步化与进度提示"
    sources: [REC-PERF-001, REQ-003]
    handoff: null
  - id: UPG-OPT-001
    type: optimization
    priority: P0
    status: planned
    title: "生产环境 JWT 密钥强制校验"
    sources: [REC-SEC-001]
    handoff: development
```

## 2. 类型枚举

| type | 前缀 | 说明 |
|------|------|------|
| feature | UPG-FEAT | 新功能或显著增强 |
| optimization | UPG-OPT | 性能、安全、鲁棒、工程 |

## 3. 与 REC 的映射规则

| 情况 | 处理 |
|------|------|
| 1 REC → 1 UPG | 直接引用，产品语言重写「方案要点」 |
| 多 REC → 1 UPG | sources 列全部 ID，UPG 标题面向用户价值 |
| 1 REC → 拆分多 UPG | 同一 REC 出现在多条 sources |
| 用户 REQ 无 REC | 仅 REQ 来源；若涉及实现风险，建议补跑 reviewer |
| REC 不纳入本版 | 写入「明确不做」，引用 REC ID + 原因 |

## 4. 存储

| 用途 | 路径 |
|------|------|
| 升级说明 | `docs/upgrades/{upgrade.id}.md` |
| 索引（可选） | `docs/upgrades/INDEX.md` |

INDEX 行：

```markdown
| UPG-20260619-iris-v2 | V2.0 | REV-20260619-english-teacher | 8 | [全文](./UPG-20260619-iris-v2.md) |
```

## 5. 跨 skill 检索

```bash
# 某 REC 是否已进入升级范围
rg "REC-PERF-001" docs/upgrades/

# 所有 P0 功能
rg "UPG-FEAT" docs/upgrades/ -B1 | rg "P0"

# 追溯矩阵
rg "追溯矩阵" docs/upgrades/ -A20
```

## 6. 推荐流水线

```
用户反馈 + 代码库
    → @iris-software-product-reviewer  →  docs/reviews/REV-*.md
    → @iris-product-upgrade-planner    →  docs/upgrades/UPG-*.md
    → @iris-ui-designer / 开发    →  按 UPG-ID 实施
```
