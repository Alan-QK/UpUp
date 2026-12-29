"""SSE 行格式化 —— Day 83。"""

from __future__ import annotations

import json
from typing import Any


def format_sse(payload: dict[str, Any]) -> str:
    """把 dict 编成一条 SSE data 事件（末尾必须有空行分隔）。

    要求：
    - 使用 json.dumps(payload, ensure_ascii=False)
    - 返回格式精确为：f\"data: {json_str}\\n\\n\"
    """
    # TODO: 返回 SSE 字符串
    raise NotImplementedError("实现 format_sse")
