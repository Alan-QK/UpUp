# Day 76 练习说明

实现 `hitl_gate.py` 中的 TODO。

建议顺序：

1. `PublishPolicy.needs_hitl` / `auto_review` / `apply_decision`
2. `ScriptedApprover.decide`
3. `run_publish_pipeline`（对齐 trace 动作名）
4. `run_demo_suite` / `render_hitl_report`

跑测试：

```bash
cd daily/2026-12-03/exercise
python3 -m pytest -q
```
