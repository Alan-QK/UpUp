"""OpenAPI 应用级元数据 —— Day 86（可靠性周）。"""

from __future__ import annotations

from typing import Any

APP_TITLE = "UpUp Agent API"

APP_DESCRIPTION = """
## UpUp Agent API（Phase 5 · Day 86）

在续聊能力之上增加**可靠性**：上游超时与客户端取消。

### 调试剧本

1. `GET /health` 探活（版本应为 0.6.0）。
2. `POST /chat` 正常首聊（不传 session_id）。
3. 用练习脚本 `python3 main.py timeout` 观察 **504 upstream timeout**。
4. 续聊 / 流式语义与 Week 17 相同；取消发生在推流中时，服务停止继续推送。

### 约定速记

- 空 `message` → **422**
- 未知 `session_id` → **404**
- 上游超时 → **504**（不写会话历史）
- 非流式取消 → **409** `request cancelled`
""".strip()

OPENAPI_TAGS: list[dict[str, str]] = [
    {"name": "meta", "description": "服务元信息与健康检查"},
    {"name": "chat", "description": "对话：非流式 JSON 与 SSE 流式（含超时/取消）"},
    {"name": "sessions", "description": "会话历史回看"},
]

SERVERS: list[dict[str, str]] = [
    {"url": "http://127.0.0.1:8000", "description": "本地开发（uvicorn 默认）"},
]


def build_fastapi_kwargs() -> dict[str, Any]:
    """构造传给 FastAPI(...) 的 OpenAPI 相关关键字参数。"""
    return {
        "title": APP_TITLE,
        "description": APP_DESCRIPTION,
        "openapi_tags": OPENAPI_TAGS,
        "servers": SERVERS,
    }
