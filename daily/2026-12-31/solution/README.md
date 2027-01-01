# Day 85 参考实现

把本目录模块复制到 `../exercise/`（覆盖同名文件）后运行：

```bash
cd ../exercise && python3 -m pytest -q
```

核心文件：`openapi_meta.py`、`models.py`、`app.py`。  
业务层（`session_store` / `chat_engine` / `sse` / `health`）与 Day 84 一致，版本升至 `0.5.0`。
