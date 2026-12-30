"""FastAPI 应用工厂 —— Day 84 参考实现。"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, SessionHistory
from session_store import InMemorySessionStore
from sse import format_sse


def create_app(store: InMemorySessionStore | None = None) -> FastAPI:
    """创建并返回 FastAPI 应用。"""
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


app = create_app()
