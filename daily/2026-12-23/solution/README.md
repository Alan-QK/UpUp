# Day 79 参考实现

对照 `demo_script.py`。建议先独立完成 `exercise/` 再来看。

验证：

```bash
tmpdir=$(mktemp -d)
cp daily/2026-12-23/solution/demo_script.py "$tmpdir/"
cp daily/2026-12-23/exercise/main.py "$tmpdir/"
cp -r daily/2026-12-23/exercise/tests "$tmpdir/"
cd "$tmpdir" && python3 -m pytest -q
```
