"""SSE 行格式化 —— Day 84（沿用 Day 83，已给齐）。"""

from __future__ import annotations

import json
from typing import Any


def format_sse(payload: dict[str, Any]) -> str:
    """把 dict 编成一条 SSE data 事件（末尾必须有空行分隔）。"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
