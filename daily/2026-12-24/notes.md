# Day 80 笔记｜里程碑：research-crew

## 1. 今天学什么？

Phase 4 收官：不学新框架，把四周积木拼成**可演示作品**。

| 积木 | 来自 | 在里程碑里的角色 |
|------|------|------------------|
| 三角色 + 黑板/总线 | Day 75 | `research_to_board` / `write` / `review` |
| 发布前 HITL | Day 76 | `approver.decide` → 才写 `published_body` |
| 循环护栏 | Day 77 | `check_exact_repeat` → `aborted_guard` |
| 成本预算 | Day 78 | `would_exceed` → `budget_exceeded` |
| 演示脚本意识 | Day 79 | `demo` / `scenario` / `report` |

前端类比：今天像把分散的 hooks（请求层、审核 Modal、限流、埋点）收成一个可上线的「最小 App」。

## 2. 核心对象怎么分层？

```text
main.py (demo / scenario / report)
  └─ ResearchCrew
       ├─ Blackboard + MessageBus
       ├─ Researcher / Writer / Reviewer
       ├─ BudgetLedger（steps → tokens → cost）
       ├─ loop_guard（exact_repeat）
       ├─ Approver（HITL）
       └─ MilestoneResult + acceptance report
```

原则：

1. **角色不互相直接调用**——只读写黑板，用总线发信号  
2. **危险/发布操作先问人**：HITL 在写入 `published_body` 之前  
3. **超限步不入账**：预算与循环护栏都是「挡住再记原因」

## 3. 架构示意（mermaid）

```mermaid
flowchart LR
  G[goal] --> R[Researcher]
  R --> B[(Blackboard)]
  B --> W[Writer]
  W --> V[Reviewer]
  V -->|revise| W
  V -->|approve| H{HITL}
  H -->|approve| P[published_body]
  H -->|reject| X[hitl_rejected]
  R -.-> L[loop_guard]
  R -.-> U[budget]
  W -.-> U
  V -.-> U
```

## 4. 演示与真调

| 模式 | 怎么用 |
|------|--------|
| Demo（默认） | `python3 main.py demo` / `scenario` / `report`，零费用 |
| 真 Chat API | 后续可把检索/写稿换成真实 LLM；本里程碑不强制 |

## 5. 坏轨迹复盘（请自己填写）

> 阶段验收要求：记录一次「坏轨迹」并分析原因。

1. **现象**（HITL 拒绝 / 循环中止 / 预算触顶 / 审校不过）：  
2. **可能原因**（缺 HITL？`force_repeat_search` 未拦？`max_steps` 太紧？弱稿未 revise？）：  
3. **我会怎么改**（升风险档 / 补断言 / 放宽预算 / 默认拒绝超时）：  

（可用 `python3 main.py scenario hitl_reject` 与 `loop_abort` / `budget_abort` 对照观察。）

## 6. 今日一句话

> 里程碑的价值不是代码行数，而是：别人按 README 能跑起来，你能讲清每一层为什么存在。

## 7. 明日预告

Day 81 起进入 **Phase 5**：FastAPI 入门——把 Agent 做成可调用的服务。

---

## 我的记录（请自己填写）

1.  
2.  
3.  
