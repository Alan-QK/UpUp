# Day 79｜演示脚本与样例任务

> 日期：2026-12-23（周三）  
> Phase 4 / Week 16 · 学习日序号：**D79 / 120**  
> 建议时长：**75 分钟**（概念 20 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清「可演示」≠ 功能清单：要有**固定拍点、口播时长、失败样例**
2. 准备 **2 条样例任务**：一条 happy 发布闭环，一条 guarded 护栏中止
3. 把 Week 16 的 **crew / HITL / loop_guard / budget** 串进约 **3 分钟**提词卡
4. 输出可复述的演示脚本与学习报告（为明日 `research-crew` 里程碑铺路）

---

## 学习内容（20 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 16 · D79）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选回顾：Day 75 三角色、Day 76 HITL、Day 77 循环护栏、Day 78 预算

重点抓住三件事：

- **演示脚本是产品资产**：别人照着卡也能讲，不依赖你现场临场发挥
- **失败路径必须上场**：只 demo 成功发布，审的人会以为没有护栏
- **时长可测**：两任务合计落在 150–210 秒，才叫「约三分钟」

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM。

### 任务

1. 完成 `exercise/demo_script.py` 中的 TODO  
   （样例任务 · 口播拍点 · 提词卡 · 完整脚本 · 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-23/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo --trace
python3 main.py --case happy_publish --cue
python3 main.py --case guarded_abort --cue --trace
python3 main.py --script
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] 恰好两条样例：`happy_publish` / `guarded_abort`
- [ ] happy：`completed`，特性含 crew + hitl + budget；动作序列对齐 `HAPPY_ACTIONS`
- [ ] guarded：`aborted_guard`，特性含 loop_guard + budget；动作序列对齐 `GUARDED_ACTIONS`
- [ ] 两任务合计口播 150–210 秒
- [ ] `render_learning_report` 含规定二级标题，并提到 Day 80
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能用一分钟讲清 research-crew 的拓扑（谁检索 / 谁写 / 谁审 / 谁放行）
- [ ] 我准备了至少一条「护栏触发」样例，而不只是成功发布
- [ ] 我的提词卡带时间轴，别人能照着念
- [ ] 我已知 Day 80：里程碑 `projects/research-crew` 验收打磨

---

## 本周预告（Week 16 · HITL 与里程碑）

| Day | 主题 |
|-----|------|
| 76 | HITL 审批节点 |
| 77 | 循环与冲突检测 |
| 78 | 多智能体成本控制 |
| **79** | **演示脚本与样例任务（今天）** |
| 80 | 里程碑：`research-crew` |

---

## 通知摘要（便于推送）

**Day 79｜演示脚本与样例任务**  
准备两条可口播样例（成功发布 + 护栏中止），把 HITL / 循环护栏 / 预算串成约 3 分钟提词卡与演示脚本。  
路径：`daily/2026-12-23/`
