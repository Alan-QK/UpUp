"""健康检查载荷 —— Day 84（版本 bump 到 0.4.0）。"""

from __future__ import annotations

from datetime import datetime, timezone

SERVICE_NAME = "upup-agent-api"
SERVICE_VERSION = "0.4.0"


def build_health_payload(*, status: str = "ok") -> dict[str, str]:
    """构造 /health 的 JSON 字典。"""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    utc_now = now.isoformat().replace("+00:00", "Z")
    return {
        "status": status,
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "utc_now": utc_now,
    }
