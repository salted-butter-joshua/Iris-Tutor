# Pipeline Phases

## Phase 1 检查点（iris-software-product-reviewer）

完成标准：
- [ ] `docs/reviews/REV-*.md` 存在
- [ ] 文首 YAML + REC 索引表
- [ ] 至少覆盖：架构、安全、性能、UX 中与用户诉求相关的项

传递给 Phase 2：`review.id`、REC 列表 URL

---

## Phase 2 检查点（iris-product-upgrade-planner）

完成标准：
- [ ] `docs/upgrades/UPG-*.md` 存在
- [ ] `source_review` = Phase 1 的 REV ID
- [ ] 每条 UPG 有 `sources`
- [ ] 含：执行摘要、路线图、明确不做、追溯矩阵
- [ ] UI 相关 UPG 标记 `handoff: iris-ui-designer`

传递给 Phase 3：需设计的 `UPG-FEAT-*` 列表

---

## Phase 3 检查点（iris-ui-designer）

完成标准：
- [ ] `docs/design/DES-*.md` 存在
- [ ] 每条 DES 链接 UPG-ID
- [ ] 使用 iris-ui-designer 设计简报模板（用户目标、布局、组件清单）
- [ ] 无前端代码

若无 UI  scope：创建 skip 说明，ITER 中 `phase3_design: waived`

---

## Phase 4 检查点（orchestrator）

完成标准：
- [ ] `docs/iterations/ITER-*.md` 存在
- [ ] artifact 索引四链齐全（或 waived 说明）
- [ ] 端到端追溯矩阵 REQ→REC→UPG→DES
- [ ] 人工评审清单未勾选（留给人工）
- [ ] `implementation: blocked`

---

## 单消息内串联写法（agent 执行）

在同一对话中按序执行，每 phase 结束输出一行进度：

```
[Phase 1/4] REV-20260619-english-teacher → docs/reviews/...
[Phase 2/4] UPG-20260619-iris-v2 → docs/upgrades/...
[Phase 3/4] DES-20260619-iris-v2 → docs/design/...
[Phase 4/4] ITER-20260619-iris-v2 → docs/iterations/... (pending_human_review)
```

Phase 4 结束后**停止**，提示用户打开 ITER 文档总审。
