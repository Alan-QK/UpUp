"""Mock Chat 引擎 —— Day 86 参考实现。"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

from models import ChatRequest, ChatResponse, Usage
from reliability import (
    RequestCancelledError,
    TimeoutSettings,
    call_with_timeout,
)
from session_store import InMemorySessionStore


@dataclass
class EngineHooks:
    """测试/演示钩子：模拟上游耗时与取消信号。"""

    forced_delay_seconds: float = 0.0
    sleep: Callable[[float], None] = field(default=time.sleep)
    is_cancelled: Callable[[], bool] | None = None


def _token_count(text: str) -> int:
    parts = [p for p in text.split() if p]
    return len(parts)


def _build_response(request: ChatRequest, store: InMemorySessionStore) -> ChatResponse:
    sid = store.resolve_session_id(request.session_id)
    turn = store.user_turn_count(sid) + 1
    store.append(sid, "user", request.message)
    reply = f"turn={turn} | echo: {request.message}"
    store.append(sid, "assistant", reply)
    prompt_tokens = _token_count(request.message)
    completion_tokens = _token_count(reply)
    return ChatResponse(
        reply=reply,
        model=request.model,
        session_id=sid,
        usage=Usage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        ),
    )


def generate_reply(
    request: ChatRequest,
    store: InMemorySessionStore,
    *,
    settings: TimeoutSettings,
    hooks: EngineHooks | None = None,
) -> ChatResponse:
    hooks = hooks or EngineHooks()
    return call_with_timeout(
        lambda: _build_response(request, store),
        work_seconds=hooks.forced_delay_seconds,
        timeout_seconds=settings.chat_timeout_seconds,
        is_cancelled=hooks.is_cancelled,
        sleep=hooks.sleep,
        tick_seconds=settings.tick_seconds,
    )


def iter_reply_deltas(reply: str) -> list[str]:
    if not reply:
        return []
    if " " in reply:
        words = reply.split()
        if not words:
            return []
        return [words[0]] + [f" {w}" for w in words[1:]]
    return list(reply)


def iter_cancellable_events(
    events: list[dict],
    *,
    is_cancelled: Callable[[], bool] | None = None,
) -> Iterator[dict]:
    for event in events:
        if is_cancelled is not None and is_cancelled():
            raise RequestCancelledError("cancelled during stream")
        yield event


def build_stream_events(
    request: ChatRequest,
    store: InMemorySessionStore,
    *,
    settings: TimeoutSettings,
    hooks: EngineHooks | None = None,
) -> list[dict]:
    resp = generate_reply(request, store, settings=settings, hooks=hooks)
    events: list[dict] = [
        {"type": "delta", "text": chunk} for chunk in iter_reply_deltas(resp.reply)
    ]
    events.append(
        {
            "type": "done",
            "reply": resp.reply,
            "model": resp.model,
            "session_id": resp.session_id,
            "usage": resp.usage.model_dump(),
        }
    )
    return events
