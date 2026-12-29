# Day 80｜里程碑：research-crew

> 日期：2026-12-24（周四）  
> Phase 4 / Week 16 · 学习日序号：**D80 / 120**  
> 建议时长：**90 分钟**（概念 15 + Coding 70 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 把 Phase 4 的能力收成一个可演示项目：`projects/research-crew`
2. 在同一条链路上同时具备：**三角色协作**、**黑板/总线**、**HITL 发布门**、**循环护栏**、**成本预算**、**场景验收**
3. 用纯标准库离线跑通 pytest（不依赖外网与真实 Chat Key）
4. 对照阶段验收清单，写出一次「坏轨迹」复盘

---

## 学习内容（15 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（**里程碑验收清单**）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选速览：Day 75 三角色 / Day 76 HITL / Day 77 循环护栏 / Day 78 预算 / Day 79 演示脚本

重点抓住三件事：

- **里程碑 ≠ 新概念堆料**：今天是「拼装 + 打磨」
- **编排层要薄**：`ResearchCrew` 只负责串联 检索 → 写作 → 审校 → 护栏/预算 → HITL → 发布
- **作品要可演示**：`python3 main.py demo` / `scenario` / `report` 必须脚本化跑通

---

## Coding 练习（70 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**安装 openai / langchain。

### 任务

1. 完成 `exercise/research_crew.py` 中 `ResearchCrew` 的 TODO（`run` / `run_scenario` / `acceptance_checklist` / `render_acceptance_report`）
2. 其余积木已给齐：黑板、总线、检索、写稿、审校、预算、循环检测、`_finish`
3. 跑通测试：

```bash
cd daily/2026-12-24/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py demo
python3 main.py scenario happy_publish
python3 main.py scenario hitl_reject
python3 main.py scenario loop_abort
python3 main.py scenario budget_abort
python3 main.py scenario revise_once
python3 main.py report
```

5. **提交里程碑**：把可运行实现同步到 [`projects/research-crew/`](../../projects/research-crew/)（本仓库已提供完整参考副本；你自学时请先做 exercise，再对照 solution / projects）

### 验收标准（对齐 Phase 4）

- [ ] 至少 2 个专职 Agent（Researcher / Writer / Reviewer）
- [ ] 有共享黑板或消息总线
- [ ] 输出包含过程痕迹（谁做了什么）
- [ ] 支持一处 HITL（发布前确认）
- [ ] 有步数/费用上限（或循环护栏早停）
- [ ] README 画清协作拓扑（见 `projects/research-crew/README.md`）
- [ ] `pytest` 全部通过（纯本地）
- [ ] 在 [`notes.md`](./notes.md)「坏轨迹复盘」写下一次观察

---

## 参考实现

先自己做。卡住超过 25 分钟再看：[`solution/`](./solution/)

打磨后的项目位置：[`projects/research-crew/`](../../projects/research-crew/)

---

## 自检清单

- [ ] 我能画出：goal → research → write → review → HITL → publish，以及护栏/预算插在哪
- [ ] 我知道 HITL 拒绝时为什么不能写 `published_body`
- [ ] 我能向同事 3 分钟讲清 research-crew 的能力边界（无真 LLM、语料检索、脚本化审批）
- [ ] Phase 4 结束后，我清楚 Phase 5 将进入服务化与评测

---

## 通知摘要（便于推送）

**Day 80｜里程碑：research-crew**  
打磨可演示多智能体：三角色 + 黑板总线 + HITL + 循环护栏 + 预算；提交 `projects/research-crew`。  
路径：`daily/2026-12-24/` · 项目：`projects/research-crew/`
