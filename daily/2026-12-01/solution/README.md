# Day 74 参考实现

先独立完成 `../exercise/`，再对照本目录 `blackboard.py`。

验证参考实现：

```bash
tmpdir=$(mktemp -d)
cp daily/2026-12-01/solution/blackboard.py "$tmpdir/"
cp -r daily/2026-12-01/exercise/tests "$tmpdir/"
cp daily/2026-12-01/exercise/main.py "$tmpdir/"
cd "$tmpdir" && python3 -m pytest -q && python3 main.py --demo
```
