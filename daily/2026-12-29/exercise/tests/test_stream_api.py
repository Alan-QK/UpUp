"""Day 83 测试：SSE /chat/stream + 非流式回归（本地 TestClient，无外网）。"""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import create_app
from chat_engine import build_stream_events, generate_reply, iter_reply_deltas
from health import SERVICE_NAME, SERVICE_VERSION
from models import ChatRequest
from sse import format_sse


def _parse_sse_events(raw: str) -> list[dict]:
    events: list[dict] = []
    for block in raw.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        for line in block.splitlines():
            if line.startswith("data:"):
                payload = line[len("data:") :].strip()
                events.append(json.loads(payload))
    return events


def test_iter_reply_deltas_with_spaces() -> None:
    assert iter_reply_deltas("echo: hello world") == ["echo:", " hello", " world"]


def test_iter_reply_deltas_no_space_chars() -> None:
    assert iter_reply_deltas("你好") == ["你", "好"]


def test_iter_reply_deltas_empty() -> None:
    assert iter_reply_deltas("") == []


def test_format_sse_shape() -> None:
    line = format_sse({"type": "delta", "text": "hi"})
    assert line == 'data: {"type": "delta", "text": "hi"}\n\n'


def test_build_stream_events_delta_then_done() -> None:
    req = ChatRequest(message="hello world", session_id="s1", model="mock-gpt")
    events = build_stream_events(req)
    assert len(events) >= 2
    assert all(e["type"] == "delta" for e in events[:-1])
    done = events[-1]
    assert done["type"] == "done"
    joined = "".join(e["text"] for e in events[:-1])
    assert joined == done["reply"] == "echo: hello world"
    assert done["model"] == "mock-gpt"
    assert done["session_id"] == "s1"
    usage = done["usage"]
    assert usage["prompt_tokens"] == 2
    assert usage["completion_tokens"] == 3
    assert usage["total_tokens"] == 5


def test_create_app_metadata() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "UpUp Agent API"
    assert app.version == SERVICE_VERSION
    desc = (app.description or "").lower()
    assert "day 83" in desc or "phase 5" in desc


def test_post_chat_still_works() -> None:
    client = TestClient(create_app())
    resp = client.post("/chat", json={"message": "ping", "session_id": "abc"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "echo: ping"
    assert body["session_id"] == "abc"


def test_post_chat_stream_ok() -> None:
    client = TestClient(create_app())
    resp = client.post(
        "/chat/stream",
        json={"message": "hello world", "session_id": "s1", "model": "mock-gpt"},
    )
    assert resp.status_code == 200
    ctype = resp.headers.get("content-type", "")
    assert "text/event-stream" in ctype

    events = _parse_sse_events(resp.text)
    assert len(events) >= 2
    assert events[-1]["type"] == "done"
    joined = "".join(e["text"] for e in events[:-1])
    assert joined == events[-1]["reply"]

    non_stream = generate_reply(
        ChatRequest(message="hello world", session_id="s1", model="mock-gpt")
    )
    assert events[-1]["reply"] == non_stream.reply
    assert events[-1]["usage"]["total_tokens"] == non_stream.usage.total_tokens


def test_post_chat_stream_empty_message_422() -> None:
    client = TestClient(create_app())
    resp = client.post("/chat/stream", json={"message": ""})
    assert resp.status_code == 422


def test_health_version_bumped() -> None:
    client = TestClient(create_app())
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["service"] == SERVICE_NAME
    assert resp.json()["version"] == "0.3.0"


def test_openapi_contains_stream() -> None:
    app = create_app()
    paths = app.openapi().get("paths") or {}
    assert "/chat" in paths
    assert "/chat/stream" in paths
    assert "post" in paths["/chat/stream"]
