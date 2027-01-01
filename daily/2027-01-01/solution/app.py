"""FastAPI 应用工厂 —— Day 86 参考实现。"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from chat_engine import EngineHooks, build_stream_events, generate_reply, iter_cancellable_events
from health import SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, SessionHistory
from openapi_meta import build_fastapi_kwargs
from reliability import RequestCancelledError, TimeoutSettings, UpstreamTimeoutError
from session_store import InMemorySessionStore
from sse import format_sse


def create_app(
    store: InMemorySessionStore | None = None,
    *,
    timeout_seconds: float = 2.0,
    forced_delay_seconds: float = 0.0,
    sleep: Callable[[float], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> FastAPI:
    """创建并返回 FastAPI 应用。"""
    session_store = store if store is not None else InMemorySessionStore()
    settings = TimeoutSettings(chat_timeout_seconds=timeout_seconds)
    hooks = EngineHooks(
        forced_delay_seconds=forced_delay_seconds,
        sleep=sleep if sleep is not None else __import__("time").sleep,
        is_cancelled=is_cancelled,
    )

    app = FastAPI(version=SERVICE_VERSION, **build_fastapi_kwargs())
    app.state.session_store = session_store
    app.state.timeout_settings = settings
    app.state.engine_hooks = hooks

    @app.get("/", tags=["meta"], summary="服务问候")
    def root() -> dict[str, str]:
        return {
            "message": "hello, agent engineer",
            "service": "upup-agent-api",
            "docs": "/docs",
        }

    @app.get("/health", tags=["meta"], summary="健康检查")
    def health() -> dict[str, str]:
        return build_health_payload()

    @app.post(
        "/chat",
        response_model=ChatResponse,
        tags=["chat"],
        summary="非流式对话（含上游超时）",
        description="上游超时返回 504；成功时语义与 Day 84/85 相同。",
        responses={
            422: {"description": "请求体校验失败"},
            504: {"description": "上游超时（LLM/工具未在限时内返回）"},
        },
    )
    def chat(body: ChatRequest, request: Request) -> ChatResponse:
        settings = request.app.state.timeout_settings
        hooks = request.app.state.engine_hooks
        try:
            return generate_reply(
                body,
                request.app.state.session_store,
                settings=settings,
                hooks=hooks,
            )
        except UpstreamTimeoutError as exc:
            raise HTTPException(status_code=504, detail="upstream timeout") from exc
        except RequestCancelledError as exc:
            raise HTTPException(status_code=409, detail="request cancelled") from exc

    @app.post(
        "/chat/stream",
        tags=["chat"],
        summary="SSE 流式对话（可中途取消）",
        description="生成阶段超时 → 504；推送阶段取消 → 停止继续推 event。",
        responses={
            422: {"description": "请求体校验失败"},
            504: {"description": "上游超时"},
        },
    )
    def chat_stream(body: ChatRequest, request: Request) -> StreamingResponse:
        settings = request.app.state.timeout_settings
        hooks = request.app.state.engine_hooks
        store = request.app.state.session_store
        try:
            events = build_stream_events(
                body,
                store,
                settings=settings,
                hooks=hooks,
            )
        except UpstreamTimeoutError as exc:
            raise HTTPException(status_code=504, detail="upstream timeout") from exc
        except RequestCancelledError as exc:
            raise HTTPException(status_code=409, detail="request cancelled") from exc

        def gen():
            try:
                for event in iter_cancellable_events(
                    events,
                    is_cancelled=hooks.is_cancelled,
                ):
                    yield format_sse(event)
            except RequestCancelledError:
                return

        return StreamingResponse(gen(), media_type="text/event-stream")

    @app.get(
        "/sessions/{session_id}",
        response_model=SessionHistory,
        tags=["sessions"],
        summary="回看会话历史",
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
