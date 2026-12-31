"""Mock Chat 引擎 —— Day 84。

流式切分沿用 Day 83（已给齐）；请实现带会话存储的 generate_reply。
"""

from __future__ import annotations

from models import ChatRequest, ChatResponse, Usage
from session_store import InMemorySessionStore


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。

    ponytail: 非真实 tokenizer；上线请换成模型官方计数或 tiktoken。
    """
    parts = [p for p in text.split() if p]
    return len(parts)


def generate_reply(
    request: ChatRequest,
    store: InMemorySessionStore,
) -> ChatResponse:
    """根据请求生成 Mock 回复，并写入会话历史。

    要求：
    1. sid = store.resolve_session_id(request.session_id)
    2. turn = store.user_turn_count(sid) + 1   # 先计数，再 append user
    3. store.append(sid, \"user\", request.message)
    4. reply = f\"turn={turn} | echo: {request.message}\"
    5. store.append(sid, \"assistant\", reply)
    6. usage：prompt 按 message 计，completion 按 reply 计（_token_count）
    7. 返回的 session_id 必须是 sid（即使请求里是 None）
    """
    # TODO: 实现
    raise NotImplementedError("实现 generate_reply")


def iter_reply_deltas(reply: str) -> list[str]:
    """把完整 reply 切成流式增量块（Day 83 规则，已给齐）。"""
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
