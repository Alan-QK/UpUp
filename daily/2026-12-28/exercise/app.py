"""FastAPI 应用工厂 —— Day 82。

在 Day 81（Hello + Health）基础上增加 POST /chat。
"""

from __future__ import annotations

from fastapi import FastAPI

from chat_engine import generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse


def create_app() -> FastAPI:
    """创建并返回 FastAPI 应用。

    要求：
    1. title="UpUp Agent API"
    2. version=SERVICE_VERSION
    3. description 含 "Day 82" 或 "Phase 5"
    4. GET /  → message/service/docs（message 含 "hello"）
    5. GET /health → build_health_payload()
    6. POST /chat → 入参 ChatRequest，返回 ChatResponse
       - 调用 generate_reply(body)
       - 建议：response_model=ChatResponse（写进 OpenAPI）
    """
    # TODO: 创建 FastAPI，注册三个路由，return app
    raise NotImplementedError("实现 create_app")


# 供 uvicorn / TestClient 导入：实现 create_app 后改为 app = create_app()
app = None
