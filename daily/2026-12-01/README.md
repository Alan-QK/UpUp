# Day 74｜共享黑板 / 消息总线

> 日期：2026-12-01（周二）  
> Phase 4 / Week 15 · 学习日序号：**D74 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清**点对点交接**、**主管路由**与**共享黑板**三种通信形态的差别
2. 实现最小 `Blackboard`：带归属与审计的共享 KV
3. 实现最小 `MessageBus`：按 topic 发布 / 订阅，并保留历史
4. 用「研究 → 写作 → 审校」三角色经黑板协作，而不是互相直接调对方函数

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 15 · D74）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾 Day 72（结构化 Brief 交接）与 Day 73（Supervisor 路由）

重点抓住三件事：

- **黑板 = 共享事实层**：谁都能读，写入带归属；适合多角色并行贡献
- **总线 = 事件通知层**：发布者不需要知道订阅者是谁
- **前端迁移**：黑板 ≈ 全局 store；总线 ≈ EventEmitter / 消息中间件；审计日志 ≈ Redux DevTools

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM（写入与协作都用确定性启发式）。

### 任务

1. 完成 `exercise/blackboard.py` 中的 TODO  
   （Blackboard / MessageBus / 三角色协作 / 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-12-01/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --goal "对比向量数据库选型要点"
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] `Blackboard.put/get` 带归属；覆盖写入会留下审计
- [ ] `MessageBus.publish` 按订阅通知，且保留 history
- [ ] `run_collaboration` 的 trace 含 post → research → write → review → done
- [ ] Writer / Reviewer **只读黑板**，不互相直接调用
- [ ] 报告含规定二级标题
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 25 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出「黑板 + 总线」相对流水线 / 主管-工人的拓扑差
- [ ] 我知道何时该用共享状态，何时点对点交接更清晰
- [ ] 我能解释：为什么写入必须带归属与审计
- [ ] 我已知明天 Day 75：周挑战 · 三角色协作综合

---

## 本周预告（Week 15 · 多智能体入门）

| Day | 主题 |
|-----|------|
| 71 | 何时用多智能体 |
| 72 | 流水线：Research → Write |
| 73 | 主管-工人模式 |
| **74** | **共享黑板 / 消息总线（今天）** |
| 75 | 周挑战：三角色协作 |

---

## 通知摘要（便于推送）

**Day 74｜共享黑板 / 消息总线**  
实现带归属审计的共享黑板与 pub/sub 总线，让研究/写作/审校经共享状态协作。  
路径：`daily/2026-12-01/`
