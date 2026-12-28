# Day 78 参考实现

对照 `cost_budget.py`。建议先独立完成 `exercise/` 再来看。

验证：

```bash
tmpdir=$(mktemp -d)
cp daily/2026-12-21/solution/cost_budget.py "$tmpdir/"
cp daily/2026-12-21/exercise/main.py "$tmpdir/"
cp -r daily/2026-12-21/exercise/tests "$tmpdir/"
cd "$tmpdir" && python3 -m pytest -q
```
