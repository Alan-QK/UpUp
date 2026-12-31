"""OpenAPI 应用级元数据 —— Day 85 参考实现。"""

from __future__ import annotations

from typing import Any

APP_TITLE = "UpUp Agent API"

# 会出现在 /docs 顶部：给联调同学看的「调试剧本」
APP_DESCRIPTION = """
## UpUp Agent API（Phase 5 · Day 85）

面向前端联调的最小 Chat API：非流式、SSE 流式、会话续聊与历史回看。

### 在 /docs 里怎么调通「续聊」

1. 先点 `GET /health`，确认服务活着。
2. 再点 `POST /chat`：请求体只填 `message`（**不要**传 `session_id`），Execute。
3. 从响应 JSON 复制 `session_id`。
4. 再次 `POST /chat`：带上刚才的 `session_id` 与新的 `message` —— 这就是**续聊**。
5. 用 `GET /sessions/{session_id}` 回看完整 user/assistant 历史。
6. （可选）`POST /chat/stream` 观察 SSE：多条 `delta` + 最终 `done`。

### 约定速记

- 空 `message` → **422**
- 未知 `session_id` 的历史查询 → **404**（不会假装成空会话）
- 当前为进程内 Mock：回复形如 `turn=N | echo: ...`，重启后会话丢失
""".strip()

OPENAPI_TAGS: list[dict[str, str]] = [
    {
        "name": "meta",
        "description": "服务元信息与健康检查",
    },
    {
        "name": "chat",
        "description": "对话：非流式 JSON 与 SSE 流式",
    },
    {
        "name": "sessions",
        "description": "会话历史回看",
    },
]

SERVERS: list[dict[str, str]] = [
    {
        "url": "http://127.0.0.1:8000",
        "description": "本地开发（uvicorn 默认）",
    }
]


def build_fastapi_kwargs() -> dict[str, Any]:
    """构造传给 FastAPI(...) 的 OpenAPI 相关关键字参数。"""
    return {
        "title": APP_TITLE,
        "description": APP_DESCRIPTION,
        "openapi_tags": OPENAPI_TAGS,
        "servers": SERVERS,
    }
