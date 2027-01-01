"""SSE 行格式化 —— Day 85（沿用 Day 84）。"""

from __future__ import annotations

import json
from typing import Any


def format_sse(payload: dict[str, Any]) -> str:
    """把 dict 编成一条 SSE data 事件。"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
