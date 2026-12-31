"""OpenAPI 应用级元数据 —— Day 85 练习（请完成 TODO）。"""

from __future__ import annotations

from typing import Any

APP_TITLE = "UpUp Agent API"

# TODO: 写成 Markdown 说明书，必须包含「续聊」调试步骤（中文），
# 让打开 /docs 的人知道：首聊不传 session_id → 复制 id → 再聊 → GET /sessions。
APP_DESCRIPTION = ""

# TODO: 提供 meta / chat / sessions 三个 tag（含 name + description）
OPENAPI_TAGS: list[dict[str, str]] = []

# TODO: 至少包含本地开发 server：http://127.0.0.1:8000
SERVERS: list[dict[str, str]] = []


def build_fastapi_kwargs() -> dict[str, Any]:
    """构造传给 FastAPI(...) 的 OpenAPI 相关关键字参数。"""
    # TODO: 返回 title / description / openapi_tags / servers
    raise NotImplementedError("请实现 build_fastapi_kwargs")
