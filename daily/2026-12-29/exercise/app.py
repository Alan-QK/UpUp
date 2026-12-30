"""FastAPI 应用工厂 —— Day 83。

在 Day 82（/、/health、/chat）基础上增加 POST /chat/stream。
非流式路由已给齐；请补全流式路由函数体。
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse
from sse import format_sse


def create_app() -> FastAPI:
    """创建并返回 FastAPI 应用。

    要求：
    1. title="UpUp Agent API"
    2. version=SERVICE_VERSION
    3. description 含 "Day 83" 或 "Phase 5"
    4. GET /、GET /health、POST /chat —— 已写好，勿改语义
    5. POST /chat/stream：入参 ChatRequest，返回 StreamingResponse
       - media_type="text/event-stream"
       - 生成器依次 yield format_sse(event)，event 来自 build_stream_events(body)
    """
    app = FastAPI(
        title="UpUp Agent API",
        version=SERVICE_VERSION,
        description="Phase 5 · Day 83 — SSE stream (POST /chat/stream)",
    )

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "message": "hello, agent engineer",
            "service": SERVICE_NAME,
            "docs": "/docs",
        }

    @app.get("/health")
    def health() -> dict[str, str]:
        return build_health_payload()

    @app.post("/chat", response_model=ChatResponse)
    def chat(body: ChatRequest) -> ChatResponse:
        return generate_reply(body)

    @app.post("/chat/stream")
    def chat_stream(body: ChatRequest) -> StreamingResponse:
        """SSE 流式聊天。

        实现提示：
            def gen():
                for event in build_stream_events(body):
                    yield format_sse(event)
            return StreamingResponse(gen(), media_type="text/event-stream")
        """
        # TODO: 返回 StreamingResponse（见上方提示）
        raise NotImplementedError("实现 chat_stream")

    return app


# 练习未完成前不要在 import 时 create_app；测试会显式调用
app = None
