# 建议文档 Schema

供 `iris-software-product-reviewer` 产出、其他 skill / 脚本解析。

## 1. 文档级 YAML（文首 fenced block）

```yaml
review:
  id: REV-20260619-english-teacher      # 必填，全局唯一
  project: string                       # 必填
  scope: string                         # 必填，评审边界
  base_ref: string                      # 可选，git ref 或目录
  generated_at: "2026-06-19T12:00:00Z" # 必填，ISO8601

summary:
  total: 12                             # REC 条数（不含 FEAT backlog）
  by_priority:
    critical: 0
    high: 3
    medium: 6
    low: 3
  by_category:                          # 键为 category 枚举
    architecture: 2
    security: 1
    robustness: 2
    performance: 2
    functionality: 1
    ux: 2
    brand: 1
    engineering: 1

items:                                  # 机器可读索引（与正文 REC 一一对应）
  - id: REC-ARCH-001
    category: architecture
    priority: high
    status: open
    title: "简短标题"
    tags: [layering, debt]
    paths: ["tutor/engine.py"]
    handoff: null                       # 或 "iris-ui-designer"
```

## 2. category 枚举

| 值 | 前缀 | 说明 |
|----|------|------|
| architecture | ARCH | 结构、模块边界、扩展性 |
| security | SEC | 鉴权、密钥、攻击面 |
| robustness | ROB | 容错、一致性、边界条件 |
| performance | PERF | 延迟、吞吐、资源 |
| functionality | FEAT | 现有功能缺口（非全新 FEAT backlog） |
| ux | UX | 交互、可访问性、反馈 |
| brand | BRAND | 定位、差异化、情感 |
| engineering | ENG | 测试、CI/CD、文档、运维 |

## 3. 单条 REC 正文（固定字段顺序）

```markdown
## REC-SEC-001 · JWT 使用默认密钥

- **分类**: security
- **优先级**: critical
- **标签**: `#jwt` `#secrets`
- **现状**: `TUTOR_JWT_SECRET` 默认值为 dev 串，生产未强制校验。
- **建议**: 启动时若 `DATABASE_URL` 为 postgres 且 secret 为默认值则 fail-fast；文档强调轮换。
- **收益**: 防止 token 伪造与横向移动。
- **关联**: `tutor/api/auth.py`, `.env.example`
- **可交给**: 开发任务
```

字段说明：

| 字段 | 必填 | 规则 |
|------|------|------|
| 标题 | 是 | ≤ 80 字 |
| 分类 | 是 | 枚举之一 |
| 优先级 | 是 | critical/high/medium/low |
| 标签 | 否 | 小写 `#tag`，便于 grep |
| 现状 | 是 | 可验证的事实 |
| 建议 | 是 | 可执行动作 |
| 收益 | 是 | 一句话 |
| 关联 | 否 | 路径或模块 |
| 可交给 | 否 | skill 名或任务类型 |

## 4. 存储与命名

| 用途 | 路径 |
|------|------|
| 默认落盘 | `docs/reviews/{review.id}.md` |
| 索引（可选） | `docs/reviews/INDEX.md` 表格追加一行 |

INDEX 行格式：

```markdown
| REV-20260619-english-teacher | 2026-06-19 | 全栈 V1 | 12 | [全文](./REV-20260619-english-teacher.md) |
```

## 5. 其他 skill 引用约定

- **按 ID 实施**：`Implement REC-PERF-002 only`
- **按分类筛选**：grep `category: performance` 或标签 `#cache`
- **状态更新**：改 YAML `items[].status` 与索引表 Status 列
- **UI 类**：筛选 `handoff: iris-ui-designer` 或 category `ux`/`brand`

## 6. grep 友好片段

```bash
# 所有 open 的高优先级项
rg "priority: high" docs/reviews/ -A2

# 按 ID 定位
rg "REC-SEC-001" docs/reviews/

# 标签
rg "#jwt" docs/reviews/
```
