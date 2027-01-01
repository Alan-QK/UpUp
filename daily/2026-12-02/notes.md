# Day 75 笔记｜周挑战：三角色协作

## 1. 一句话定位

把 Week 15 的三块积木拼成可演示系统：**语料研究 + 成稿写作 + 审校打回**，通信走**黑板（事实）+ 总线（信号）**，全程留下 **trace**。

## 2. 本周能力怎么拼

| Day | 你带走的能力 | 今日怎么用 |
|-----|--------------|------------|
| 71 | 先判断该不该拆角色 | 三角色各有专职，不是三个聊天窗口 |
| 72 | 结构化交接 / 空 findings 失败 | Researcher 产出带 `source_id` 的 Finding |
| 73 | 路由与角色边界 | Writer 不回搜语料；Reviewer 不代笔 |
| 74 | 黑板 + 总线 | 大内容进 board，事件只带 keys |

```text
orchestrator ──post goal──► Blackboard
       │                         ▲
       │                    put/get（归属+审计）
       ▼                         │
MessageBus ◄── research.done / write.done / review.done / revise.requested
       │
       ├── Researcher：语料检索 → findings
       ├── Writer：findings → draft（可修订）
       └── Reviewer：draft → verdict（approve | revise）
```

## 3. 为什么周挑战要加「打回」？

Day 74 的三角色是**单程流水**：写完就审，审完就结束。真实协作经常是：

1. 审校发现问题  
2. **不直接改对方的稿**（否则角色糊掉）  
3. 发 `revise.requested` 信号  
4. Writer **覆盖**黑板的 `draft`  
5. 再审一次  

这和前端「CR 打回 → 改 PR → 再 review」同构。

约束：

- `max_rounds`：防止审校 / 改稿死循环  
- 超轮次仍不合格 → `needs_work`（可演示的失败态，不是静默成功）

## 4. 审校规则（今日启发式）

练习里不用 LLM，用三条硬规则模拟「审校标准」：

1. `len(draft) < MIN_DRAFT_LEN` → 太短  
2. 缺少 `## 来源` 小节 → 结构不合格  
3. findings 的 `source_id` 没出现在正文 → 引用缺失  

全过 → `approve`；否则 → `revise`（附 `reasons`）。

> 生产里这些规则会换成模型 + 清单；**骨架不变**：Reviewer 只写 verdict，Writer 才改稿。

## 5. Trace 两种标准剧本

**Happy path（一轮通过）**

```text
post → research → write → review → done
status = approved
```

**打回一次再通过**

```text
post → research → write → review → request_revise → revise → review → done
status = approved, rounds = 2
```

演示时优先秀第二种：观众立刻看懂「多智能体」不是串三个 `print`。

## 6. 前端迁移对照

| Agent 概念 | 前端直觉 |
|------------|----------|
| findings / draft / review 槽位 | 全局 store 里的命名字段 |
| request_revise | 审核驳回事件 |
| Writer 覆盖 draft | 表单根据驳回原因重提 |
| audit log | 谁在何时改了共享状态 |
| max_rounds | 重试上限 / 熔断 |

产品化时，把 `trace` 渲成时间线，把 `review.reasons` 渲成驳回标签即可。

## 7. 常见坑

1. **Reviewer 直接改 draft**：角色重新粘成单 Agent，调试更难  
2. **事件塞全文**：总线 payload 膨胀；应只发 keys，正文放黑板  
3. **无 source_id**：成稿无法溯源，RAG / 多 Agent 都会翻车  
4. **无 max_rounds**：revise 循环可把费用打爆  
5. **只测 happy path**：打回路径才是周挑战的区分度

## 8. 自测口令

```bash
cd daily/2026-12-02/exercise
python3 -m pytest -q
python3 main.py --revise-demo
python3 main.py --report
```

看到 `request_revise` 与第二轮 `revise`，并且最终 `approved`，今天就算过关。

## 9. 明日预告

**Day 76｜HITL 审批节点**：在自动审校之外，加一道「发布前人工确认」——人机协作的最小可控点。
