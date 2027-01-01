"""Day 82 测试：Chat 契约 + Mock 引擎（本地 TestClient，无外网）。"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import create_app
from chat_engine import generate_reply
from health import SERVICE_NAME, SERVICE_VERSION, build_health_payload
from models import ChatRequest, ChatResponse, Usage


def test_chat_request_rejects_empty_message() -> None:
    try:
        ChatRequest(message="")
        assert False, "空 message 应触发 ValidationError"
    except ValidationError:
        pass


def test_chat_request_defaults() -> None:
    req = ChatRequest(message="hi")
    assert req.message == "hi"
    assert req.session_id is None
    assert req.model == "mock-gpt"


def test_generate_reply_echo_and_usage() -> None:
    req = ChatRequest(message="hello world", session_id="s1", model="mock-gpt")
    resp = generate_reply(req)
    assert isinstance(resp, ChatResponse)
    assert resp.reply == "echo: hello world"
    assert resp.model == "mock-gpt"
    assert resp.session_id == "s1"
    assert resp.usage.prompt_tokens == 2
    assert resp.usage.completion_tokens == 3  # echo: / hello / world
    assert resp.usage.total_tokens == 5
    assert resp.usage.total_tokens == (
        resp.usage.prompt_tokens + resp.usage.completion_tokens
    )


def test_create_app_metadata() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "UpUp Agent API"
    assert app.version == SERVICE_VERSION
    desc = (app.description or "").lower()
    assert "day 82" in desc or "phase 5" in desc


def test_health_still_works() -> None:
    client = TestClient(create_app())
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == SERVICE_NAME
    assert body["version"] == SERVICE_VERSION


def test_post_chat_ok() -> None:
    client = TestClient(create_app())
    resp = client.post(
        "/chat",
        json={"message": "ping", "session_id": "abc", "model": "mock-gpt"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "echo: ping"
    assert body["model"] == "mock-gpt"
    assert body["session_id"] == "abc"
    usage = body["usage"]
    assert usage["prompt_tokens"] == 1
    assert usage["completion_tokens"] == 2  # echo: / ping
    assert usage["total_tokens"] == 3


def test_post_chat_empty_message_422() -> None:
    client = TestClient(create_app())
    resp = client.post("/chat", json={"message": ""})
    assert resp.status_code == 422


def test_openapi_contains_chat() -> None:
    app = create_app()
    paths = app.openapi().get("paths") or {}
    assert "/" in paths
    assert "/health" in paths
    assert "/chat" in paths
    assert "post" in paths["/chat"]


def test_usage_model_shape() -> None:
    usage = Usage(prompt_tokens=1, completion_tokens=2, total_tokens=3)
    assert usage.total_tokens == 3


def test_build_health_payload_still_ok() -> None:
    payload = build_health_payload()
    assert payload["status"] == "ok"
    assert payload["utc_now"].endswith("Z")
