"""Chat / Session API 模型 —— Day 85 练习（请为字段补 description + examples）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """POST /chat 与 /chat/stream 共用请求体。"""

    # TODO: 为下列字段补 description 与 examples（message 的 examples 建议含 "hello"）
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    model: str = "mock-gpt"


class Usage(BaseModel):
    """Token 用量（Mock 估算）。"""

    # TODO: 可选——给三个计数字段补 description / examples
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    """POST /chat 响应体。"""

    # TODO: 可选——补 description / examples，至少让 reply、session_id 可读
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
