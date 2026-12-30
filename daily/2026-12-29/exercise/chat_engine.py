"""Mock Chat 引擎 —— Day 83。

非流式 generate_reply 已给齐；请实现流式切分与事件列表。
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
    """把完整 reply 切成流式增量块。

    规则：
    1. 若 reply 含空格：按空白拆词；第一块原样，后续块前加一个空格
       例：\"echo: hello world\" → [\"echo:\", \" hello\", \" world\"]
    2. 否则：按单字符切
       例：\"你好\" → [\"你\", \"好\"]
    3. 空串 → []
    """
    # TODO: 按规则返回 list[str]
    raise NotImplementedError("实现 iter_reply_deltas")


def build_stream_events(request: ChatRequest) -> list[dict]:
    """构造 SSE 事件列表（先全部算完，再交给 StreamingResponse yield）。

    要求：
    1. 先调用 generate_reply(request) 得到完整 ChatResponse
    2. 对 resp.reply 调用 iter_reply_deltas，每个块产出：
       {"type": "delta", "text": <chunk>}
    3. 最后追加一条 done：
       {
         "type": "done",
         "reply": resp.reply,
         "model": resp.model,
         "session_id": resp.session_id,
         "usage": {
           "prompt_tokens": ...,
           "completion_tokens": ...,
           "total_tokens": ...,
         },
       }
    4. usage 用 dict（resp.usage.model_dump() 即可），方便 JSON 序列化
    """
    # TODO: 返回 list[dict]
    raise NotImplementedError("实现 build_stream_events")
