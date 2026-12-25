"""FastAPI 应用工厂 —— Day 81。

目标：Hello + Health。明天才开始 Chat。
"""

from __future__ import annotations

from fastapi import FastAPI

from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload


def create_app() -> FastAPI:
    """创建并返回 FastAPI 应用。

    要求：
    1. title="UpUp Agent API"
    2. version=SERVICE_VERSION
    3. description 里提到 Day 81 或 Phase 5（任意含 "Day 81" 或 "Phase 5" 的短句即可）
    4. GET /  → JSON：message / service / docs
       - message 必须包含 "hello"（大小写不敏感即可，推荐小写短语）
       - service == SERVICE_NAME
       - docs == "/docs"
    5. GET /health → 直接返回 build_health_payload()
    """
    # TODO: 创建 FastAPI 实例并注册两个路由，最后 return app
    raise NotImplementedError("实现 create_app")


# 供 uvicorn / TestClient 导入：`uvicorn app:app`
app = None  # 实现 create_app 后改为：app = create_app()
