# Day 76｜HITL 审批节点

> 日期：2026-12-03（周四）  
> Phase 4 / Week 16 · 学习日序号：**D76 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清 **发布前 HITL** 解决什么：自动审校之后、真正对外发布之前，暂停等人确认
2. 区分 Day 59 工具确认 vs 今日发布门：一层防副作用，一层防对外事故
3. 实现可注入的 `Approver`（单测用 `ScriptedApprover`），覆盖批准 / 拒绝 / 改稿 / 超时
4. 用风险策略决定哪些内容必须过人审，并留下可回放 `trace`

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 16 · D76）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选回顾：Day 59 HITL 确认钩子、Day 75 三角色协作

重点抓住三件事：

- **门在发布，不在聊天**：稿子再漂亮，没批准就不能 publish
- **机器先筛，人再批**：自动审校失败直接 aborted，别骚扰审批人
- **钩子可注入**：生产接 UI/工单；单测用脚本化决策队列

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM。

### 任务

1. 完成 `exercise/hitl_gate.py` 中的 TODO  
   （风险策略 · 自动审校 · ScriptedApprover · 发布流水线 · 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-03/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --branch low --trace
python3 main.py --branch approve --trace
python3 main.py --branch reject --trace
python3 main.py --branch changes --trace
python3 main.py --branch timeout --trace
python3 main.py --branch abort --trace
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] low + 默认策略：跳过 HITL，直接 `published`
- [ ] medium/high：进入 `pending_hitl`，按决策映射终态
- [ ] 拒绝 / 改稿 / 超时：`published_body` 为空
- [ ] 自动审校失败：`aborted`，不调用 Approver
- [ ] `render_hitl_report` 含规定二级标题，并提到 Day 77
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能讲清：工具级 HITL 与发布级 HITL 各自防什么
- [ ] 我知道为何「机器审校失败」不应进入人审队列
- [ ] 我能用 ScriptedApprover 钉死批准 / 拒绝 / 改稿 / 超时
- [ ] 我已知明天 Day 77：冲突与循环检测

---

## 本周预告（Week 16 · HITL 与里程碑）

| Day | 主题 |
|-----|------|
| **76** | **HITL 审批节点（今天）** |
| 77 | 冲突与循环检测 |
| 78 | 多智能体成本控制 |
| 79 | 演示脚本与样例任务 |
| 80 | 里程碑：`research-crew` |

---

## 通知摘要（便于推送）

**Day 76｜HITL 审批节点**  
在自动审校之后加一道发布前人工确认：按风险策略批准/拒绝/改稿/超时，并留下可回放 trace。  
路径：`daily/2026-12-03/`
