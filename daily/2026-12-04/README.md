# Day 77｜循环与冲突检测

> 日期：2026-12-04（周五）  
> Phase 4 / Week 16 · 学习日序号：**D77 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清 **循环/冲突检测** 解决什么：拦空转，而不是等步数耗尽
2. 区分 Day 47 `max_steps` vs 今日模式护栏：硬顶 vs 内容敏感早停
3. 实现四类规则：`exact_repeat` / `frequency` / `ping_pong` / `write_conflict`
4. 用可回放 `trace` 证明「哪一步、哪条规则」触发中止

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 16 · D77）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选回顾：Day 47 终止条件、Day 74 黑板、Day 76 HITL

重点抓住三件事：

- **模式检测先于步数上限**：病态行为应秒停
- **指纹不含 agent，乒乓才含**：重复劳动 vs 角色拉扯
- **违规不落库**：history / blackboard 保持干净，便于复盘

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM。

### 任务

1. 完成 `exercise/loop_guard.py` 中的 TODO  
   （四类 check · apply · 受防护会话 · 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-04/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --case happy --trace
python3 main.py --case exact_repeat --trace
python3 main.py --case frequency --trace
python3 main.py --case ping_pong --trace
python3 main.py --case write_conflict --trace
python3 main.py --case ping_pong --no-ping-pong --trace
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] happy：`ok`，黑板含 findings / article
- [ ] exact_repeat / frequency / ping_pong / write_conflict：各自 `aborted`
- [ ] 违规步不写入 history / blackboard
- [ ] `detect_ping_pong=False` 时乒乓用例可跑通
- [ ] `render_loop_report` 含规定二级标题，并提到 Day 78
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能讲清：max_steps 与模式检测各自防什么
- [ ] 我知道为何 fingerprint 不含 agent
- [ ] 我能说出写冲突的三条宽松规则
- [ ] 我已知下周缓冲前还有 Day 78–80：成本控制 → 演示 → research-crew 里程碑

---

## 本周预告（Week 16 · HITL 与里程碑）

| Day | 主题 |
|-----|------|
| 76 | HITL 审批节点 |
| **77** | **冲突与循环检测（今天）** |
| 78 | 多智能体成本控制 |
| 79 | 演示脚本与样例任务 |
| 80 | 里程碑：`research-crew` |

---

## 通知摘要（便于推送）

**Day 77｜循环与冲突检测**  
给多智能体运行时加四类护栏：连续重复、窗口频控、角色乒乓、黑板写冲突；违规即 abort 并留下 trace。  
路径：`daily/2026-12-04/`
