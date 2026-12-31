# Day 85 练习｜完善 OpenAPI

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
python3 -m pytest -q
python3 main.py openapi
python3 main.py demo
```

待完成：`openapi_meta.py`、`models.py`（字段说明/示例）、`app.py`（注入元数据 + 路由 tags/summary/responses）。  
业务续聊逻辑已给齐。
