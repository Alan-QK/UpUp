"""健康检查载荷 —— Day 82 参考实现（版本随 Chat 接口升至 0.2.0）。"""

from __future__ import annotations

from datetime import datetime, timezone

SERVICE_NAME = "upup-agent-api"
SERVICE_VERSION = "0.2.0"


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
