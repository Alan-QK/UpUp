"""Day 84 测试：会话存储 + 续聊 + 流式回归（本地 TestClient，无外网）。"""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import create_app
from chat_engine import build_stream_events, generate_reply
from health import SERVICE_NAME, SERVICE_VERSION
from models import ChatRequest
from session_store import InMemorySessionStore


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


def test_resolve_issues_new_id_for_none() -> None:
    store = InMemorySessionStore()
    sid = store.resolve_session_id(None)
    assert isinstance(sid, str) and len(sid) >= 8
    assert store.has_session(sid)
    assert store.get_messages(sid) == []


def test_resolve_blank_also_issues_new_id() -> None:
    store = InMemorySessionStore()
    sid = store.resolve_session_id("   ")
    assert store.has_session(sid)
    assert sid.strip() != "" 


def test_append_and_user_turn_count() -> None:
    store = InMemorySessionStore()
    sid = store.resolve_session_id("s-demo")
    assert store.user_turn_count(sid) == 0
    store.append(sid, "user", "hi")
    store.append(sid, "assistant", "turn=1 | echo: hi")
    store.append(sid, "user", "again")
    assert store.user_turn_count(sid) == 2
    msgs = store.get_messages(sid)
    assert len(msgs) == 3
    assert msgs[0].role == "user" and msgs[0].content == "hi"
    # 副本隔离
    msgs.append(msgs[0])
    assert len(store.get_messages(sid)) == 3


def test_generate_reply_assigns_session_and_increments_turn() -> None:
    store = InMemorySessionStore()
    r1 = generate_reply(ChatRequest(message="hello"), store)
    assert r1.session_id
    assert r1.reply == "turn=1 | echo: hello"
    assert r1.usage.prompt_tokens == 1
    # "turn=1 | echo: hello" → ["turn=1", "|", "echo:", "hello"] → 4
    assert r1.usage.completion_tokens == 4
    assert r1.usage.total_tokens == 5

    r2 = generate_reply(
        ChatRequest(message="world", session_id=r1.session_id),
        store,
    )
    assert r2.session_id == r1.session_id
    assert r2.reply == "turn=2 | echo: world"
    assert store.user_turn_count(r1.session_id) == 2
    assert len(store.get_messages(r1.session_id)) == 4


def test_create_app_metadata() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "UpUp Agent API"
    assert app.version == SERVICE_VERSION
    desc = (app.description or "").lower()
    assert "day 84" in desc or "phase 5" in desc


def test_post_chat_multi_turn_and_history() -> None:
    store = InMemorySessionStore()
    client = TestClient(create_app(store))

    first = client.post("/chat", json={"message": "hi"})
    assert first.status_code == 200
    body1 = first.json()
    sid = body1["session_id"]
    assert sid
    assert body1["reply"] == "turn=1 | echo: hi"

    second = client.post("/chat", json={"message": "yo", "session_id": sid})
    assert second.status_code == 200
    assert second.json()["reply"] == "turn=2 | echo: yo"
    assert second.json()["session_id"] == sid

    hist = client.get(f"/sessions/{sid}")
    assert hist.status_code == 200
    messages = hist.json()["messages"]
    assert [m["role"] for m in messages] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert messages[0]["content"] == "hi"
    assert messages[2]["content"] == "yo"


def test_get_unknown_session_404() -> None:
    client = TestClient(create_app())
    resp = client.get("/sessions/no-such-session")
    assert resp.status_code == 404


def test_post_chat_stream_writes_same_store() -> None:
    store = InMemorySessionStore()
    client = TestClient(create_app(store))

    bootstrap = client.post("/chat", json={"message": "one"})
    sid = bootstrap.json()["session_id"]

    resp = client.post(
        "/chat/stream",
        json={"message": "two", "session_id": sid, "model": "mock-gpt"},
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")

    events = _parse_sse_events(resp.text)
    assert events[-1]["type"] == "done"
    assert events[-1]["session_id"] == sid
    assert events[-1]["reply"] == "turn=2 | echo: two"
    joined = "".join(e["text"] for e in events[:-1])
    assert joined == events[-1]["reply"]
    assert store.user_turn_count(sid) == 2


def test_build_stream_events_uses_store() -> None:
    store = InMemorySessionStore()
    events = build_stream_events(ChatRequest(message="hello world"), store)
    assert events[-1]["type"] == "done"
    assert events[-1]["reply"].startswith("turn=1 |")
    assert events[-1]["session_id"]
    assert store.has_session(events[-1]["session_id"])


def test_empty_message_422_on_both_routes() -> None:
    client = TestClient(create_app())
    assert client.post("/chat", json={"message": ""}).status_code == 422
    assert client.post("/chat/stream", json={"message": ""}).status_code == 422


def test_health_version_bumped() -> None:
    client = TestClient(create_app())
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["service"] == SERVICE_NAME
    assert resp.json()["version"] == "0.4.0"


def test_openapi_contains_sessions() -> None:
    app = create_app()
    paths = app.openapi().get("paths") or {}
    assert "/chat" in paths
    assert "/chat/stream" in paths
    assert "/sessions/{session_id}" in paths
    assert "get" in paths["/sessions/{session_id}"]
