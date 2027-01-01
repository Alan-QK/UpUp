# Day 86 练习｜超时与取消

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
python3 -m pytest -q
python3 main.py demo
python3 main.py timeout
```

待完成：`reliability.py`、`chat_engine.py`（`generate_reply` / `iter_cancellable_events`）、`app.py`（504 / 409 / 流式停止）。
