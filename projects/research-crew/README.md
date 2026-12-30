# research-crew · Phase 4 里程碑

可演示的多智能体调研写作流水线：三角色协作 + 黑板/总线 + HITL 发布门 + 循环护栏 + 成本预算 + 场景验收。

> 本里程碑默认使用 **本地语料检索** 与 **ScriptedApprover**，无需 API Key，可离线演示与回归。

## 能力

- ≥2 专职 Agent：`Researcher` / `Writer` / `Reviewer`（外加编排器）
- 共享黑板（事实）+ 消息总线（信号）
- 过程痕迹可回放（每步 role / action / detail）
- 发布前 HITL：medium/high 必须人审；reject 不写 `published_body`
- 循环护栏：相同 search 指纹 → `aborted_guard`
- 全局预算：steps → tokens → cost，超限步不入账
- `demo` / `scenario` / `report` 子命令

## 架构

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

```text
goal → Researcher(search) → findings
     → Writer(draft) → Reviewer(verdict)
     → [revise?] → HITL → published_body
护栏：loop_guard + budget ledger 贯穿全程
```

## 安装

```bash
cd projects/research-crew
python3 -m pip install --user -r requirements.txt
```

## 运行

```bash
python3 main.py demo
python3 main.py scenario happy_publish
python3 main.py scenario hitl_reject
python3 main.py scenario loop_abort
python3 main.py scenario budget_abort
python3 main.py scenario revise_once
python3 main.py report
```

## 测试

```bash
python3 -m pytest -q
```

## 模块结构

| 文件 | 职责 |
|------|------|
| `research_crew.py` | 编排层：crew / 护栏 / 预算 / HITL / 场景 / 验收报告 |
| `main.py` | CLI 入口 |
| `tests/` | 离线回归 |

## 学习来源

对应课程 Day 80：`daily/2026-12-24/`
