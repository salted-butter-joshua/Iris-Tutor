---
iteration:
  id: ITER-20260619-four-skills
  project: Iris English Teacher
  version_target: V2.0
  generated_at: "2026-06-19T18:45:00Z"
  status: approved
artifacts:
  review: REV-20260619-four-skills-search
  upgrade: UPG-20260619-four-skills-v2
  design: DES-20260619-four-skills-v2
  requirements: [REQ-001, REQ-002, REQ-003]
gates:
  phase1_review: approved
  phase2_upgrade: approved
  phase3_design: approved
  implementation: allowed

trace:
  - req: REQ-001
    rec: [REC-FEAT-001, REC-FEAT-002, REC-UX-001, REC-BRAND-001]
    upg: [UPG-FEAT-001, UPG-FEAT-003, UPG-FEAT-004, UPG-FEAT-005, UPG-FEAT-006]
    des: [DES-001, DES-003]
  - req: REQ-002
    rec: [REC-FEAT-003, REC-ARCH-001]
    upg: [UPG-FEAT-002, UPG-OPT-002]
    des: [DES-002]
  - req: REQ-003
    rec: [REC-UX-001]
    upg: [UPG-FEAT-001]
    des: [DES-001, DES-003, DES-004]
---

# 迭代评审包 · Iris V2 听说读写与题库检索

## 用户原始诉求

- **体验**：目前只有语法练习；卡片形式可以接受。
- **需求**：希望提升**听说读写全方位**能力（非仅语法）。
- **缺口**：没有按**题型 / 类型**（如语法题）检索、筛选题目的功能。

## 执行摘要

V2.0 MVP 已实施：**练习 Hub**、**多 Skill API**（grammar + reading）、**题库检索**、**四维统计**、**出题等待态**。听力/写作仍为「即将上线」；口语通过对话入口；语义检索（UPG-OPT-002）留 V2.1。

## artifact 索引

| 类型 | ID | 路径 | 状态 |
|------|-----|------|------|
| 评审 | REV-20260619-four-skills-search | [docs/reviews/REV-20260619-four-skills-search.md](reviews/REV-20260619-four-skills-search.md) | approved |
| 升级 | UPG-20260619-four-skills-v2 | [docs/upgrades/UPG-20260619-four-skills-v2.md](upgrades/UPG-20260619-four-skills-v2.md) | in_progress |
| 设计 | DES-20260619-four-skills-v2 | [docs/design/DES-20260619-four-skills-v2.md](design/DES-20260619-four-skills-v2.md) | implemented |

## 端到端追溯矩阵

| REQ | REC | UPG | DES | 人工批注 |
|-----|-----|-----|-----|----------|
| REQ-001 全方位能力 | REC-FEAT-001, REC-FEAT-002 | UPG-FEAT-001, 003, 004, 006 | DES-001, DES-003 | MVP: grammar+reading |
| REQ-002 题型检索 | REC-FEAT-003 | UPG-FEAT-002 | DES-002 | `/library` + GET /api/items |
| REQ-003 保留卡片 | REC-UX-001 | UPG-FEAT-001 | DES-001, DES-003, DES-004 | |

## V2.0 MVP 实施顺序（批准后）

1. ~~`UPG-FEAT-003`~~ ✓
2. ~~`UPG-FEAT-002`~~ ✓
3. ~~`UPG-FEAT-001` + `DES-001`~~ ✓
4. ~~`UPG-OPT-001` + `DES-004`~~ ✓（同步出题 + 增强 Loading）
5. ~~`UPG-FEAT-004`~~ ✓ · ~~`UPG-FEAT-006`~~ ✓

## 人工评审清单

- [x] 技术 REC 是否准确、优先级是否合理
- [x] UPG 范围是否与用户诉求一致（听说读写 + 检索）
- [x] V2.0 MVP 范围是否可接受（写作/深度口语延后）
- [x] UI 设计（Hub、题库、阅读/听力卡）是否符合 Iris 品牌
- [x] 批准后再执行

---

[Phase 1/4] REV → approved  
[Phase 2/4] UPG → in_progress (MVP done)  
[Phase 3/4] DES → implemented  
[Phase 4/4] ITER → **approved / implementation allowed**
