# Exercise · Day 82 Chat 接口设计

完成三处 TODO：

1. `models.py` → `ChatRequest` / `Usage` / `ChatResponse`
2. `chat_engine.py` → `generate_reply`
3. `app.py` → `create_app`（保留 `/`、`/health`，新增 `POST /chat`）

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
python3 -m pytest -q
python3 main.py demo
python3 main.py routes
```
