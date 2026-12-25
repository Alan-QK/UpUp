"""Day 81 测试：Hello + Health（本地 TestClient，无外网）。"""

from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import create_app
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload


def test_build_health_payload_shape() -> None:
    payload = build_health_payload()
    assert payload["status"] == "ok"
    assert payload["service"] == SERVICE_NAME
    assert payload["version"] == SERVICE_VERSION
    assert payload["utc_now"].endswith("Z")
    # 能被解析为时间
    datetime.fromisoformat(payload["utc_now"].replace("Z", "+00:00"))


def test_build_health_payload_custom_status() -> None:
    payload = build_health_payload(status="degraded")
    assert payload["status"] == "degraded"


def test_create_app_metadata() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "UpUp Agent API"
    assert app.version == SERVICE_VERSION
    desc = (app.description or "").lower()
    assert "day 81" in desc or "phase 5" in desc


def test_root_endpoint() -> None:
    client = TestClient(create_app())
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert "hello" in str(body.get("message", "")).lower()
    assert body["service"] == SERVICE_NAME
    assert body["docs"] == "/docs"


def test_health_endpoint() -> None:
    client = TestClient(create_app())
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == SERVICE_NAME
    assert body["version"] == SERVICE_VERSION
    assert body["utc_now"].endswith("Z")


def test_openapi_contains_paths() -> None:
    app = create_app()
    paths = app.openapi().get("paths") or {}
    assert "/" in paths
    assert "/health" in paths
