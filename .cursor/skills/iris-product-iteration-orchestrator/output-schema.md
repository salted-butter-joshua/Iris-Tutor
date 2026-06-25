# 迭代编排 Schema

## ID 体系

| ID | 产出 skill | 说明 |
|----|------------|------|
| `REQ-NNN` | orchestrator / upgrade-planner | 用户需求 |
| `REV-{date}-{slug}` | iris-software-product-reviewer | 评审文档 |
| `REC-{CAT}-NNN` | iris-software-product-reviewer | 单条技术建议 |
| `UPG-{date}-{slug}` | iris-product-upgrade-planner | 升级说明 |
| `UPG-FEAT-NNN` / `UPG-OPT-NNN` | iris-product-upgrade-planner | 升级条目 |
| `DES-{date}-{slug}` | iris-ui-designer | 设计汇总 |
| `DES-NNN` | iris-ui-designer | 单页/单功能设计简报 |
| `ITER-{date}-{slug}` | iris-product-iteration-orchestrator | 人工评审总包 |

## 目录结构

```
docs/
├── iterations/
│   ├── INDEX.md
│   └── ITER-20260619-iris-v2.md      # 总包（人工入口）
├── reviews/
│   └── REV-20260619-english-teacher.md
├── upgrades/
│   └── UPG-20260619-iris-v2.md
└── design/
    └── DES-20260619-iris-v2.md
```

## ITER YAML（必填）

```yaml
iteration:
  id: ITER-20260619-iris-v2
  project: Iris English Teacher
  version_target: V2.0
  generated_at: "2026-06-19T16:00:00Z"
  status: pending_human_review

artifacts:
  review: REV-20260619-english-teacher
  upgrade: UPG-20260619-iris-v2
  design: DES-20260619-iris-v2

gates:
  phase1_review: pending
  phase2_upgrade: pending
  phase3_design: pending
  implementation: blocked

trace:
  - req: REQ-001
    rec: [REC-PERF-001]
    upg: UPG-FEAT-001
    des: DES-001
```

## DES 单条格式（Phase 3）

```markdown
## DES-001 · 练习加载页

- **来源**: `UPG-FEAT-001`
- **用户目标**: 知道 Iris 正在出题，不焦虑
- **设计简报**: （iris-ui-designer 模板字段）
- **关键组件**: LoadingCard, ProgressHint
- **状态**: pending
```

## 人工批准后

1. 更新 `ITER.gates.*` → `approved`
2. 更新 `ITER.status` → `approved`
3. 开发任务引用：`Implement UPG-FEAT-001 per DES-001`

## grep

```bash
rg "ITER-20260619" docs/
rg "UPG-FEAT-001" docs/
```
