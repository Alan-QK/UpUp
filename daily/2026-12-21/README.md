# Day 78｜多智能体成本控制

> 日期：2026-12-21（周一）  
> Phase 4 / Week 16 · 学习日序号：**D78 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清多智能体为何会**放大账单**：角色数 × 步数 × token，不是线性「多聊几句」
2. 区分 Day 47 `max_steps` / Day 77 模式护栏 / 今日**预算账本**：硬顶、病态早停、费用托底
3. 实现全局 `max_steps` + `max_tokens` + `max_cost_usd`，**先估价再入账**，超预算不落账
4. 用可回放 `trace` 证明「哪一步、哪条限额」触发中止，并按 agent 汇总用量

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 16 · D78）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选回顾：Day 14 Token 与成本、Day 47 步数上限、Day 77 循环检测

重点抓住三件事：

- **全局池优先于单角色感觉**：Supervisor 再省，三个工人各烧一轮仍会爆
- **估价 → 通过 → 入账**：超限那一步不计费、不占步数
- **成本和 token 不是一回事**：便宜模型 token 多也可能比贵模型便宜

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM。

### 任务

1. 完成 `exercise/cost_budget.py` 中的 TODO  
   （估价 · 入账检查 · 受预算会话 · 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-21/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --case happy --trace
python3 main.py --case step_limit --trace
python3 main.py --case token_limit --trace
python3 main.py --case cost_limit --trace
python3 main.py --case amplify --trace
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] happy：`ok`，账本与 per-agent 汇总正确
- [ ] step_limit / token_limit / cost_limit：各自 `budget_exceeded`，超限步不入账
- [ ] amplify：展示多角色并行烧 token 的放大效应（仍可在预算内结束或按配置截断）
- [ ] 检查优先级：`steps` → `tokens` → `cost`
- [ ] `render_budget_report` 含规定二级标题，并提到 Day 79
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能用一句话解释：为何「每人看起来还行」加起来会爆预算
- [ ] 我知道估价与入账为何必须原子（先 check 再 charge）
- [ ] 我能说出 steps / tokens / cost 三层限额各自防什么
- [ ] 我已知 Day 79：演示脚本与样例任务（把护栏讲给人听）

---

## 本周预告（Week 16 · HITL 与里程碑）

| Day | 主题 |
|-----|------|
| 76 | HITL 审批节点 |
| 77 | 冲突与循环检测 |
| **78** | **多智能体成本控制（今天）** |
| 79 | 演示脚本与样例任务 |
| 80 | 里程碑：`research-crew` |

---

## 通知摘要（便于推送）

**Day 78｜多智能体成本控制**  
给多智能体运行时加全局 step / token / 费用预算：先估价再入账，超限即中止并留下 per-agent 用量 trace。  
路径：`daily/2026-12-21/`
