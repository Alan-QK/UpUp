"""Chat / Session API 模型 —— Day 85 参考实现（含 OpenAPI 字段说明与示例）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """POST /chat 与 /chat/stream 共用请求体。"""

    message: str = Field(
        ...,
        min_length=1,
        description="用户本轮输入；空串会被拒绝（422）",
        examples=["hello"],
    )
    session_id: str | None = Field(
        default=None,
        description="会话 ID；首聊可省略（服务端签发），续聊必须带上",
        examples=[None],
    )
    model: str = Field(
        default="mock-gpt",
        description="模型名（练习为 Mock，可原样回传）",
        examples=["mock-gpt"],
    )


class Usage(BaseModel):
    """Token 用量（Mock 估算）。"""

    prompt_tokens: int = Field(..., description="按空白分词估算的 prompt token 数", examples=[1])
    completion_tokens: int = Field(
        ...,
        description="按空白分词估算的 completion token 数",
        examples=[4],
    )
    total_tokens: int = Field(..., description="prompt + completion", examples=[5])


class ChatResponse(BaseModel):
    """POST /chat 响应体。"""

    reply: str = Field(
        ...,
        description="助手回复；Mock 形如 turn=N | echo: ...",
        examples=["turn=1 | echo: hello"],
    )
    model: str = Field(..., description="实际使用的模型名", examples=["mock-gpt"])
    session_id: str | None = Field(
        default=None,
        description="会话 ID（首聊时由服务端签发）",
        examples=["a1b2c3d4e5f67890"],
    )
    usage: Usage


class ChatMessage(BaseModel):
    """会话里的一条消息。"""

    role: str = Field(..., description="消息角色：user 或 assistant", examples=["user"])
    content: str = Field(..., description="消息文本", examples=["hello"])


class SessionHistory(BaseModel):
    """GET /sessions/{session_id} 响应体。"""

    session_id: str = Field(..., description="会话 ID", examples=["a1b2c3d4e5f67890"])
    messages: list[ChatMessage] = Field(
        ...,
        description="按时间顺序的消息列表（user/assistant 交替）",
    )
