# Day 77 练习说明

实现 `loop_guard.py` 中的 TODO。

建议顺序：

1. `check_exact_repeat` / `check_frequency` / `check_ping_pong` / `check_write_conflict`
2. `evaluate_tool_call` / `apply_tool_call` / `apply_write`
3. `run_guarded_session`（对齐 trace 动作名）
4. `run_demo_suite` / `render_loop_report`

跑测试：

```bash
cd daily/2026-12-04/exercise
python3 -m pytest -q
```
