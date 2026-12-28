# Day 73 笔记｜主管-工人模式

## 1. 一句话定位

**主管-工人（Supervisor–Worker）**：一个调度者按任务类型把活分给专职工人；每次通常只打一个工人，靠**路由表**而不是串行交接链。

## 2. 和流水线差在哪？

| | 流水线（Day 72） | 主管-工人（今天） |
|--|------------------|-------------------|
| 形态 | A → B → C 固定顺序 | Supervisor 选 1 个 Worker |
| 交接 | 结构化 Brief 一路传 | 任务进、结果出；工人之间默认不传 |
| 适合 | 稳定多阶段工序 | 异构请求、按类型分流 |
| 风险 | 空交接 | 分错工人 / 未知任务硬塞 |

```text
                    ┌─ research worker
请求 ──► Supervisor ┼─ write worker
                    ├─ code worker
                    └─ ops worker
                         （或 reject / escalate）
```

## 3. 为什么要有 Supervisor？

前端类比：

- **API 网关**：按 path / 业务类型转发到下游服务
- **任务队列消费者**：按 `job.type` 选 handler
- **客服路由**：售前 / 售后 / 技术支持分流

没有 Supervisor 时，你要么：

1. 做一个「全能 Agent」——协调税和提示词爆炸；或
2. 让用户自己选工人——产品体验差

Supervisor 的价值是：**把「选谁干」从模型自由发挥，变成可测规则（必要时再让模型辅助分类）**。

## 4. 路由表 = 合约

今天练习的最小规则（关键词命中，优先级从高到低）：

| worker_kind | 典型信号词 |
|-------------|------------|
| `code` | 代码、实现、bug、重构、函数、API 接口实现 |
| `ops` | 部署、发布、重启、监控、告警、回滚 |
| `write` | 撰写、成稿、润色、大纲、博客、README |
| `research` | 调研、检索、资料、对比、选型、研究 |
| （都不命中） | `reject` |
| （多类强冲突且难判） | `escalate` |

原则：

1. **宁可拒绝，也不乱派**——错派比拒答更贵（工人白跑 + 结果不可信）
2. **优先级明确**——「调研后写一篇」若今天只允许单工人，应 escalate 或拆成两任务（Day 75 再做三角色）
3. **规则可单测**——分类函数必须纯、确定、无 LLM

真实项目里可用 LLM 做分类，但**仍要有白名单与兜底**：模型说 `delete_prod` 也不能落到没有权限的工人。

## 5. 工人专职（边界）

| 工人 | 可以做 | 不可以做 |
|------|--------|----------|
| research | 整理资料要点 | 写最终长文 / 改代码 |
| write | 基于输入起草短文 | 去「调研」或「部署」 |
| code | 给出实现草稿/修补建议 | 直接发生产 |
| ops | 给出运维检查清单 | 改业务代码逻辑 |

Supervisor **只调度，不替工人干活**（今天的 `dispatch` 里 Supervisor 自己不生成正文）。

## 6. Trace：路由决策的黑匣子

成功路径建议固定四步：

```text
[supervisor] classify → kind=research score=…
[supervisor] assign   → worker=research
[research]   work     → …
[supervisor] done     → ok
```

失败路径：

```text
[supervisor] classify → kind=reject reason=…
[supervisor] reject   → …
```

或：

```text
[supervisor] classify → kind=escalate reason=…
[supervisor] escalate → needs_human
```

调试时先问：是分类错了，还是工人执行差？没有 classify 事件，你分不清。

## 7. 今日实现骨架（无 LLM）

1. `normalize_task`：清洗文本  
2. `classify_task`：关键词打分 → 唯一 kind / reject / escalate  
3. `WORKER_REGISTRY`：kind → 可调用工人  
4. `dispatch`：分类 → 分派 → 执行 → 汇总 `DispatchResult` + trace  
5. `render_supervisor_report`：学习报告

把 `classify_task` 换成 LLM 分类器、把工人换成 Tool Agent，**编排形状不变**。

## 8. 与前后日的关系

```text
Day 71：该不该拆多 Agent
Day 72：若拆且工序固定 → 流水线
Day 73：若请求异构、需分流 → 主管-工人   ← 今天
Day 74：多角色要共享中间状态 → 黑板/总线
Day 75：三角色综合（研究+写作+审校）
```

## 9. 常见坑

| 坑 | 修好 |
|----|------|
| 未知任务默认塞给 research | 显式 reject |
| 分类靠「感觉」无法测 | 纯函数 + 固定演示集 |
| Supervisor 自己把活干了 | 只路由，执行交给工人 |
| 多意图任务硬选一个 | escalate，留给人拆或明日多步 |

## 10. 今日一句话

> 主管-工人 = 可测路由表 + 专职工人 + 可回放分派 trace；分不清就拒绝或升级，不要瞎派。

## 11. 明日预告

Day 74：共享黑板 / 消息总线——多角色读写同一份共享状态，而不只是点对点交接。

---

## 我的记录（请自己填写）

1.  
2.  
3.  
