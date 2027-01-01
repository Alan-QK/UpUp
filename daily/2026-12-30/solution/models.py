"""Chat / Session API 模型 —— Day 84 参考实现。"""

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


class ChatMessage(BaseModel):
    """会话里的一条消息。"""

    role: str
    content: str


class SessionHistory(BaseModel):
    """GET /sessions/{session_id} 响应体。"""

    session_id: str
    messages: list[ChatMessage]
