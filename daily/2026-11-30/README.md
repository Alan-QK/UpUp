# Day 73｜主管-工人模式

> 日期：2026-11-30（周一）  
> Phase 4 / Week 15 · 学习日序号：**D73 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清主管-工人与流水线的差别：**路由分派** vs **串行交接**
2. 实现最小 Supervisor：分类任务 → 选工人 → 执行 → 回传结果
3. 用 `trace` 证明「谁被选中、为什么被选中」
4. 处理未知任务：拒绝 / 升级，而不是硬塞给随便一个工人

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-04-memory-multiagent.md`](../../curriculum/phases/phase-04-memory-multiagent.md)（Week 15 · D73）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾 Day 72：流水线是 A→B；今天是 Supervisor → 某一个 Worker

重点抓住三件事：

- **路由表是合约**：任务类型 → 工人，不靠「模型随便挑」
- **工人专职**：research / write / code / ops 各干各的，互不越权
- **前端迁移**：Supervisor ≈ 网关 / 调度中心；工人 ≈ 微服务；trace ≈ 网关 access log

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user pytest
```

只用标准库 + pytest。**不要**调用 LLM（分类与执行都用确定性启发式）。

### 任务

1. 完成 `exercise/supervisor.py` 中的 TODO  
   （分类 / 路由 / 工人执行 / 主管调度 / 报告）
2. `main.py` **已给齐**，阅读即可
3. 跑通测试：

```bash
cd daily/2026-11-30/exercise
python3 -m pytest -q
```

4. 手工试跑：

```bash
python3 main.py --demo
python3 main.py --task "调研向量数据库选型资料"
python3 main.py --report
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无网络）
- [ ] `classify_task` 按关键词打出唯一 `worker_kind`
- [ ] 未知 / 模糊任务走 `reject` 或 `escalate`，不瞎分派
- [ ] `dispatch` 的 trace 顺序含 classify → assign → work → done（成功路径）
- [ ] 报告含规定二级标题
- [ ] 全程标准库

---

## 参考实现

先自己做。卡住超过 25 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出 Supervisor → Workers 的路由图（含拒绝/升级分支）
- [ ] 我知道流水线与主管-工人各自适合什么任务形态
- [ ] 我能解释：为什么路由规则要可测试、可回放，而不是黑盒
- [ ] 我已知明天 Day 74：共享黑板 / 消息总线

---

## 本周预告（Week 15 · 多智能体入门）

| Day | 主题 |
|-----|------|
| 71 | 何时用多智能体 |
| 72 | 流水线：Research → Write |
| **73** | **主管-工人模式（今天）** |
| 74 | 共享黑板 / 消息总线 |
| 75 | 周挑战：三角色协作 |

---

## 通知摘要（便于推送）

**Day 73｜主管-工人模式**  
实现 Supervisor 按任务类型路由到专职工人：分类 → 分派 → 执行，并用 trace 回放路由决策。  
路径：`daily/2026-11-30/`
