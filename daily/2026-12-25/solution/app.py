"""FastAPI 应用工厂 —— Day 81 参考实现。"""

from __future__ import annotations

from fastapi import FastAPI

from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload


def create_app() -> FastAPI:
    """创建并返回 FastAPI 应用。"""
    app = FastAPI(
        title="UpUp Agent API",
        version=SERVICE_VERSION,
        description="Phase 5 · Day 81 — FastAPI Hello + Health",
    )

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "message": "hello, agent engineer",
            "service": SERVICE_NAME,
            "docs": "/docs",
        }

    @app.get("/health")
    def health() -> dict[str, str]:
        return build_health_payload()

    return app


app = create_app()
