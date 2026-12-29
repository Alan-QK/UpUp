"""健康检查载荷 —— Day 81。

前端类比：给探活用的「心跳接口」响应体，越稳越好猜。
"""

from __future__ import annotations

from datetime import datetime, timezone

SERVICE_NAME = "upup-agent-api"
SERVICE_VERSION = "0.1.0"


def build_health_payload(*, status: str = "ok") -> dict[str, str]:
    """构造 /health 的 JSON 字典。

    必须包含键：
    - status: 健康状态（默认 "ok"）
    - service: SERVICE_NAME
    - version: SERVICE_VERSION
    - utc_now: 当前 UTC 时间，ISO 8601，后缀 Z（例如 2026-12-25T01:00:00Z）

    提示：
    - 用 datetime.now(timezone.utc)
    - isoformat 后把 "+00:00" 替换成 "Z"，或手动格式化到秒
    """
    # TODO: 返回包含 status / service / version / utc_now 的 dict
    raise NotImplementedError("实现 build_health_payload")
