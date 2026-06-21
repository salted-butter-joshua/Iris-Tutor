# 示例（节选）

## 示例 REC 条目

```markdown
## REC-PERF-001 · 练习出题同步阻塞请求线程

- **分类**: performance
- **优先级**: high
- **标签**: `#llm` `#latency`
- **现状**: `/api/practice/start` 在 threadpool 内同步调用 LangGraph + LLM，单次 20–40s，占用 worker。
- **建议**: 改为异步任务（job id + 轮询/SSE）；或至少单独 worker 池 + 超时与取消。
- **收益**: 避免并发练习时 API 整体卡顿，改善可扩展性。
- **关联**: `tutor/api/routes/practice.py`, `tutor/graph/practice_graph.py`
- **可交给**: 开发任务

## REC-BRAND-001 · 产品情感定位未在前端首屏传达

- **分类**: brand
- **优先级**: medium
- **标签**: `#onboarding` `#positioning`
- **现状**: 登录后直接进入练习，缺少 Iris「温暖陪练」的价值主张与进度激励。
- **建议**: 增加轻量 onboarding（3 步）+ 今日目标卡片；视觉交给 iris-ui-designer。
- **收益**: 降低首日流失，强化品牌记忆点。
- **关联**: `web/app/`
- **可交给**: iris-ui-designer
```

## 示例 FEAT backlog 行

| ID | 功能点 | 用户价值 | 复杂度 |
|----|--------|----------|--------|
| FEAT-001 | 练习历史与错题导出 PDF | 复习场景、家长/教师共用 | L |
| FEAT-002 | 发音跟读题型插件 | 差异化、口语闭环 | XL |

## 示例摘要结论

**结论**：V1 主链路可用，部署与 LLM 接缝已打通；当前最大风险是 JWT 默认密钥与 LLM 同步阻塞。优先处理 REC-SEC-001、REC-PERF-001、REC-UX-001。
