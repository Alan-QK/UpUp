# Day 75｜周挑战：三角色协作

> 日期：2026-12-02（周三）  
> Phase 4 / Week 15 · 学习日序号：**D75 / 120**  
> 建议时长：**90 分钟**（复盘 20 + Coding 60 + 自检 10）

---

## 今日目标

学完今天，你能够：

1. 把本周能力拼成可演示的三角色闭环：**研究 → 写作 → 审校（可打回）**
2. 用**语料检索**产出带 `source_id` 的 findings，而不是假字符串
3. 用黑板存事实、总线发信号；审校**只写 verdict，不直接改稿**
4. 用 `max_rounds` 约束改稿循环，输出可回放的 trace

---

## 学习内容（20 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 15 · D75）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选回顾：Day 72–74 的 `solution/`

重点抓住三件事：

- **周挑战验收过程，不验收文采**：观众要看到谁写了什么、为何打回、如何改稿
- **角色边界**：Researcher 检索；Writer 成稿；Reviewer 裁决
- **打回闭环**：revise ≠ 无限循环；`max_rounds` 是保险丝

---

## Coding 练习（60 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM。

### 任务

1. 完成 `exercise/research_crew.py` 中的 TODO  
   （黑板/总线 · 语料检索 · 三角色 · 打回闭环 · 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-02/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --goal "对比向量数据库选型要点"
python3 main.py --revise-demo
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] Researcher 基于语料产出 `Finding`（含 source_id）
- [ ] Writer / Reviewer 只经黑板协作，不互相直接调用
- [ ] happy path trace：`post → research → write → review → done`
- [ ] 打回路径含 `request_revise` 与第二轮 `revise`
- [ ] `max_rounds=1` 且弱稿时 status=`needs_work`
- [ ] 报告含规定二级标题，并提到 Day 76
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 25 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出：goal → research → write → review → (revise)* → done
- [ ] 我能解释：为什么 Reviewer 不该直接改 draft
- [ ] 我知道 Day 72 / 73 / 74 各自贡献了拓扑的哪一块
- [ ] 我已知下周 Day 76：HITL 审批节点

---

## 本周回顾（Week 15 · 多智能体入门）

| Day | 主题 |
|-----|------|
| 71 | 何时用多智能体 |
| 72 | 流水线：Research → Write |
| 73 | 主管-工人模式 |
| 74 | 共享黑板 / 消息总线 |
| **75** | **周挑战：三角色协作（今天）** |

---

## 通知摘要（便于推送）

**Day 75｜周挑战：三角色协作**  
综合语料检索、黑板总线与审校打回，跑通研究→写作→审校可演示闭环。  
路径：`daily/2026-12-02/`
