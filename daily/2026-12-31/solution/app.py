"""FastAPI 应用工厂 —— Day 85 参考实现（OpenAPI 可调试体验）。"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from chat_engine import build_stream_events, generate_reply
from health import SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, SessionHistory
from openapi_meta import build_fastapi_kwargs
from session_store import InMemorySessionStore
from sse import format_sse


def create_app(store: InMemorySessionStore | None = None) -> FastAPI:
    """创建并返回 FastAPI 应用。"""
    session_store = store if store is not None else InMemorySessionStore()

    app = FastAPI(version=SERVICE_VERSION, **build_fastapi_kwargs())
    app.state.session_store = session_store

    @app.get(
        "/",
        tags=["meta"],
        summary="服务问候",
        description="返回欢迎信息与文档入口路径。",
    )
    def root() -> dict[str, str]:
        return {
            "message": "hello, agent engineer",
            "service": "upup-agent-api",
            "docs": "/docs",
        }

    @app.get(
        "/health",
        tags=["meta"],
        summary="健康检查",
        description="探活与版本核对；部署与联调的第一步。",
    )
    def health() -> dict[str, str]:
        return build_health_payload()

    @app.post(
        "/chat",
        response_model=ChatResponse,
        tags=["chat"],
        summary="非流式对话",
        description=(
            "发送一条用户消息并返回完整 JSON。"
            "首聊可省略 session_id；续聊请带上上一次响应中的 session_id。"
        ),
        responses={422: {"description": "请求体校验失败（例如空 message）"}},
    )
    def chat(body: ChatRequest, request: Request) -> ChatResponse:
        return generate_reply(body, request.app.state.session_store)

    @app.post(
        "/chat/stream",
        tags=["chat"],
        summary="SSE 流式对话",
        description=(
            "与 /chat 相同的会话语义，但以 text/event-stream 推送："
            "多条 {type:delta,text}，最后一条 {type:done,...}。"
            "Swagger UI 对流式展示有限，完整联调建议用 curl 或前端 fetch stream。"
        ),
        responses={422: {"description": "请求体校验失败（例如空 message）"}},
    )
    def chat_stream(body: ChatRequest, request: Request) -> StreamingResponse:
        store = request.app.state.session_store

        def gen():
            for event in build_stream_events(body, store):
                yield format_sse(event)

        return StreamingResponse(gen(), media_type="text/event-stream")

    @app.get(
        "/sessions/{session_id}",
        response_model=SessionHistory,
        tags=["sessions"],
        summary="回看会话历史",
        description="按 session_id 返回已写入的 user/assistant 消息列表。",
        responses={404: {"description": "session not found"}},
    )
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
