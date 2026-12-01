# Day 73 参考实现

先独立完成 `../exercise/`，再对照本目录 `supervisor.py`。

验证参考实现：

```bash
tmpdir=$(mktemp -d)
cp daily/2026-11-30/solution/supervisor.py "$tmpdir/"
cp -r daily/2026-11-30/exercise/tests "$tmpdir/"
cp daily/2026-11-30/exercise/main.py "$tmpdir/"
cd "$tmpdir" && python3 -m pytest -q && python3 main.py --demo
```
