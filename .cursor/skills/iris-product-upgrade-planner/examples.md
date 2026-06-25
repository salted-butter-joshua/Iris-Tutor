# 示例（节选）

## 用户诉求 → REQ

**用户原话**：「点开始练习要等半分钟，不知道有没有卡住。」

```markdown
| REQ-003 | 练习启动耗时长且缺少进度反馈 | 焦虑、不确定是否失败 | P0 |
```

## REC → UPG 转译

**REC-PERF-001**（技术）：`/api/practice/start` 同步 LLM 阻塞 20–40s。

**UPG-FEAT-001**（产品）：

- **用户价值**：点击「开始练习」后立刻有反馈，不再怀疑卡死。
- **方案要点**：
  - 返回 jobId，前端轮询或 SSE 显示「Iris 正在出题…」
  - 超时 60s 可取消并重试
  - 错误态友好文案，非 500 白屏
- **成功指标**：首字节反馈 < 2s；完整出题 P95 < 45s
- **来源**: `REC-PERF-001`, `REQ-003`

## 市场段落示例

**趋势**：机会 — AI 口语陪练需求增长，但通用 Chat 产品同质化；**细分「结构化练习 + 对话纠错」**仍有空间。  
**受众契合**：中高 — B1–B2 自学者与 README 定位一致；需强化 onboarding 降低首日流失。  
**依据**：Duolingo/Speak 强调每日 streak 与口语；Iris 差异化在 grammar+SRS+recast（待竞品页验证）。

## 明确不做示例

| REC-ENG-005 | CI 多环境矩阵 | V2 范围外；单机 Docker 部署已满足当前用户 |

## 调用示例

```
@iris-product-upgrade-planner
输入：
- 用户：注册成功了但练习太慢；希望更像学姐聊天而不是考试
- 评审：docs/reviews/REV-20260619-english-teacher.md
输出：docs/upgrades/UPG-20260619-iris-v2.md
```
