"""FastAPI 应用工厂 —— Day 84。

在 Day 83（/chat + /chat/stream）上接入会话存储，并增加 GET /sessions/{id}。
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, SessionHistory
from session_store import InMemorySessionStore
from sse import format_sse


def create_app(store: InMemorySessionStore | None = None) -> FastAPI:
    """创建并返回 FastAPI 应用。

    要求：
    1. title=\"UpUp Agent API\"，version=SERVICE_VERSION
    2. description 含 \"Day 84\" 或 \"Phase 5\"
    3. 使用传入的 store；若为 None 则 new InMemorySessionStore()
    4. 把 store 挂到 app.state.session_store
    5. GET /、GET /health —— 已写好
    6. POST /chat、POST /chat/stream —— 从 request.app.state.session_store 取 store
    7. GET /sessions/{session_id}：
       - has_session 为 False → HTTP 404，detail=\"session not found\"
       - 否则返回 SessionHistory(session_id, messages)
    """
    session_store = store if store is not None else InMemorySessionStore()

    app = FastAPI(
        title="UpUp Agent API",
        version=SERVICE_VERSION,
        description="Phase 5 · Day 84 — session store + session_id continuity",
    )
    app.state.session_store = session_store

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
        # TODO: 用 request.app.state.session_store 调用 generate_reply
        raise NotImplementedError("实现 chat")

    @app.post("/chat/stream")
    def chat_stream(body: ChatRequest, request: Request) -> StreamingResponse:
        """SSE 流式聊天（写历史一次，再推 delta/done）。"""
        # TODO: 从 app.state 取 store；生成器 yield format_sse(event)
        raise NotImplementedError("实现 chat_stream")

    @app.get("/sessions/{session_id}", response_model=SessionHistory)
    def get_session(session_id: str, request: Request) -> SessionHistory:
        """回看会话历史。"""
        # TODO: 404 或返回 SessionHistory
        raise NotImplementedError("实现 get_session")

    return app


# 练习未完成前不要在 import 时 create_app；测试会显式调用
app = None
