"""Mock Chat 引擎 —— Day 83 参考实现。"""

from __future__ import annotations

from models import ChatRequest, ChatResponse, Usage


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。

    ponytail: 非真实 tokenizer；上线请换成模型官方计数或 tiktoken。
    """
    parts = [p for p in text.split() if p]
    return len(parts)


def generate_reply(request: ChatRequest) -> ChatResponse:
    """根据请求生成 Mock 回复（与 Day 82 相同）。"""
    reply = f"echo: {request.message}"
    prompt_tokens = _token_count(request.message)
    completion_tokens = _token_count(reply)
    return ChatResponse(
        reply=reply,
        model=request.model,
        session_id=request.session_id,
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


def build_stream_events(request: ChatRequest) -> list[dict]:
    """构造 SSE 事件列表：若干 delta + 一条 done。"""
    resp = generate_reply(request)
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
