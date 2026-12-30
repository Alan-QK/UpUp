"""Mock Chat 引擎 —— Day 82。

今天不调真实 LLM：确定性 echo，方便 pytest，也零费用。
以后接真模型时，优先只改本文件。
"""

from __future__ import annotations

from models import ChatRequest, ChatResponse, Usage


def _token_count(text: str) -> int:
    """极简估算：按空白分词；空串记 0。

    ponytail: 非真实 tokenizer；上线请换成模型官方计数或 tiktoken。
    """
    parts = [p for p in text.split() if p]
    return len(parts)


def generate_reply(request: ChatRequest) -> ChatResponse:
    """根据请求生成 Mock 回复。

    规则：
    1. reply == f"echo: {request.message}"
    2. model == request.model
    3. session_id 原样回传 request.session_id
    4. usage:
       - prompt_tokens = _token_count(request.message)
       - completion_tokens = _token_count(reply)
       - total_tokens = prompt_tokens + completion_tokens
    """
    # TODO: 按规则构造 ChatResponse 并 return
    raise NotImplementedError("实现 generate_reply")
