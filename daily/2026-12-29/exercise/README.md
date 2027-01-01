# Exercise · Day 83 SSE 流式接口

Day 82 的契约与非流式路由**已给齐**。今天只补流式三处：

1. `chat_engine.py` → `iter_reply_deltas` / `build_stream_events`
2. `sse.py` → `format_sse`
3. `app.py` → `POST /chat/stream`（`StreamingResponse`）

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
python3 -m pytest -q
python3 main.py demo
python3 main.py routes
```
