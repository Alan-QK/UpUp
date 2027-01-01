"""Mock Chat 引擎 —— Day 86（超时包装 + 流式取消）。

请完成带 TODO 的函数；其余辅助函数已给齐。
"""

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
    """测试/演示钩子：模拟上游耗时与取消信号。

    生产环境里：
    - forced_delay_seconds ≈ 真实 LLM 耗时（不可控）
    - is_cancelled ≈ request.is_disconnected
    - sleep ≈ await asyncio.sleep / 真实等待
    """

    forced_delay_seconds: float = 0.0
    sleep: Callable[[float], None] = field(default=time.sleep)
    is_cancelled: Callable[[], bool] | None = None


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。"""
    parts = [p for p in text.split() if p]
    return len(parts)


def _build_response(request: ChatRequest, store: InMemorySessionStore) -> ChatResponse:
    """真正写会话并构造响应（只在限时成功后调用）。"""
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
    """限时生成 Mock 回复；超时/取消时不写会话。

    要求：
    1. hooks 默认 EngineHooks()
    2. 用 call_with_timeout 包裹 lambda: _build_response(request, store)
    3. 参数映射：
       - work_seconds = hooks.forced_delay_seconds
       - timeout_seconds = settings.chat_timeout_seconds
       - is_cancelled = hooks.is_cancelled
       - sleep = hooks.sleep
       - tick_seconds = settings.tick_seconds
    4. 直接返回 call_with_timeout 的结果（异常向上抛）
    """
    # TODO: 实现这里
    raise NotImplementedError("实现 generate_reply")


def iter_reply_deltas(reply: str) -> list[str]:
    """把完整 reply 切成流式增量块（沿用 Day 83）。"""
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
    """按顺序产出事件；若中途取消则停止（不再继续 yield）。

    要求：
    1. 对每个 event，先检查 cancel：若 is_cancelled 存在且返回 True，
       抛出 RequestCancelledError("cancelled during stream")，且不再 yield 后续
    2. 否则 yield 该 event
    3. is_cancelled 为 None 时，行为等于逐个 yield
    """
    # TODO: 实现这里
    raise NotImplementedError("实现 iter_cancellable_events")


def build_stream_events(
    request: ChatRequest,
    store: InMemorySessionStore,
    *,
    settings: TimeoutSettings,
    hooks: EngineHooks | None = None,
) -> list[dict]:
    """先限时 generate_reply，再切成 delta + done（取消检查留给推送层）。"""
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
