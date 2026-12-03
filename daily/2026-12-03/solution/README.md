# Day 76 参考实现

对照 `hitl_gate.py`。先自己做 exercise，再看这里。

关键点：

1. 自动审校失败 → `aborted`，**不调用** Approver
2. low + `auto_publish_low=True` → 跳过 HITL，直接 publish
3. medium/high → `pending_hitl` → 人审决策映射终态
4. 只有 `approve` 才写入 `published_body`
