"""Mock Chat 引擎 —— Day 85（沿用 Day 84，业务已给齐）。"""

from __future__ import annotations

from models import ChatRequest, ChatResponse, Usage
from session_store import InMemorySessionStore


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。"""
    parts = [p for p in text.split() if p]
    return len(parts)


def generate_reply(
    request: ChatRequest,
    store: InMemorySessionStore,
) -> ChatResponse:
    """根据请求生成 Mock 回复，并写入会话历史。"""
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


def iter_reply_deltas(reply: str) -> list[str]:
    """把完整 reply 切成流式增量块。"""
    if not reply:
        return []
    if " " in reply:
        words = reply.split()
        if not words:
            return []
        return [words[0]] + [f" {w}" for w in words[1:]]
    return list(reply)


def build_stream_events(
    request: ChatRequest,
    store: InMemorySessionStore,
) -> list[dict]:
    """构造 SSE 事件：先 generate_reply（写历史一次），再切 delta + done。"""
    resp = generate_reply(request, store)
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
