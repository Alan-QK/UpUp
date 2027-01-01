"""Chat API 的请求 / 响应模型 —— Day 82。

前端类比：这就是你们约定的 TypeScript interface + zod schema。
请按 docstring 补全字段，使 tests/ 全部通过。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """POST /chat 请求体。

    要求：
    - message: str，必填，Field(..., min_length=1)（空串应 422）
    - session_id: str | None = None
    - model: str = "mock-gpt"
    """

    # TODO: 声明三个字段
    ...


class Usage(BaseModel):
    """Token 用量。

    要求字段（均为 int）：
    - prompt_tokens
    - completion_tokens
    - total_tokens
    """

    # TODO: 声明三个 int 字段
    ...


class ChatResponse(BaseModel):
    """POST /chat 响应体。

    要求：
    - reply: str
    - model: str
    - session_id: str | None = None
    - usage: Usage
    """

    # TODO: 声明四个字段
    ...
