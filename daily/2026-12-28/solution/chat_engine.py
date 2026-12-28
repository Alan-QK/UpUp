"""Mock Chat 引擎 —— Day 82 参考实现。"""

from __future__ import annotations

from models import ChatRequest, ChatResponse, Usage


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。

    ponytail: 非真实 tokenizer；上线请换成模型官方计数或 tiktoken。
    """
    parts = [p for p in text.split() if p]
    return len(parts)


def generate_reply(request: ChatRequest) -> ChatResponse:
    """根据请求生成 Mock 回复。"""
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
