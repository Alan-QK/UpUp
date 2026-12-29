# Day 78 练习说明

实现 `cost_budget.py` 中的 TODO。

建议顺序：

1. `estimate_llm_cost_usd` / `estimate_event`
2. `would_exceed`（优先级：steps → tokens → cost）
3. `charge`（违规不改账本）
4. `run_budgeted_session`（对齐 trace 动作名）
5. `run_demo_suite` / `render_budget_report`

跑测试：

```bash
cd daily/2026-12-21/exercise
python3 -m pytest -q
```
