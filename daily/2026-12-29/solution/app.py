"""FastAPI 应用工厂 —— Day 83 参考实现。"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse
from sse import format_sse


def create_app() -> FastAPI:
    """创建并返回 FastAPI 应用。"""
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
        def gen():
            for event in build_stream_events(body):
                yield format_sse(event)

        return StreamingResponse(gen(), media_type="text/event-stream")

    return app


app = create_app()
