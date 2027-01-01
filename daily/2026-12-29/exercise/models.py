"""Chat API 的请求 / 响应模型 —— Day 83（沿用 Day 82，已给齐）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """POST /chat 与 /chat/stream 共用请求体。"""

    message: str = Field(..., min_length=1)
    session_id: str | None = None
    model: str = "mock-gpt"


class Usage(BaseModel):
    """Token 用量。"""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    """POST /chat 响应体。"""

    reply: str
    model: str
    session_id: str | None = None
    usage: Usage
