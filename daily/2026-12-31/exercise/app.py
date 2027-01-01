"""FastAPI 应用工厂 —— Day 85 练习（业务已给齐，请补 OpenAPI 装饰）。"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, SessionHistory
from openapi_meta import build_fastapi_kwargs
from session_store import InMemorySessionStore
from sse import format_sse


def create_app(store: InMemorySessionStore | None = None) -> FastAPI:
    """创建并返回 FastAPI 应用。"""
    session_store = store if store is not None else InMemorySessionStore()

    # TODO: 用 build_fastapi_kwargs() 注入 title/description/openapi_tags/servers
    # 现在只有 version，/docs 顶栏几乎没说明书。
    app = FastAPI(version=SERVICE_VERSION)
    # 提示完成后应类似：
    # app = FastAPI(version=SERVICE_VERSION, **build_fastapi_kwargs())
    _ = build_fastapi_kwargs  # 占位，避免未使用导入被误删；实现后可去掉这行

    app.state.session_store = session_store

    # TODO: 为下列路由补 tags / summary / description；
    # GET /sessions/{session_id} 还必须在 responses 里声明 404。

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
    def chat(body: ChatRequest, request: Request) -> ChatResponse:
        return generate_reply(body, request.app.state.session_store)

    @app.post("/chat/stream")
    def chat_stream(body: ChatRequest, request: Request) -> StreamingResponse:
        store = request.app.state.session_store

        def gen():
            for event in build_stream_events(body, store):
                yield format_sse(event)

        return StreamingResponse(gen(), media_type="text/event-stream")

    @app.get("/sessions/{session_id}", response_model=SessionHistory)
    def get_session(session_id: str, request: Request) -> SessionHistory:
        store: InMemorySessionStore = request.app.state.session_store
        if not store.has_session(session_id):
            raise HTTPException(status_code=404, detail="session not found")
        return SessionHistory(
            session_id=session_id,
            messages=store.get_messages(session_id),
        )

    return app


# 练习脚手架：不在 import 时强制 create_app()（与 Day 81+ 习惯一致，避免 meta TODO 阻断收集）
app = None  # type: ignore[assignment]
