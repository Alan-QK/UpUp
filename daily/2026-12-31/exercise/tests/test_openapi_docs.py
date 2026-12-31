"""Day 85 测试：OpenAPI 可调试体验 + 续聊回归（本地 TestClient，无外网）。"""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import create_app
from health import SERVICE_NAME, SERVICE_VERSION
from models import ChatRequest
from openapi_meta import APP_TITLE, OPENAPI_TAGS, SERVERS, build_fastapi_kwargs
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


def _message_schema(openapi: dict) -> dict:
    schemas = (openapi.get("components") or {}).get("schemas") or {}
    assert "ChatRequest" in schemas
    return schemas["ChatRequest"]


def test_build_fastapi_kwargs_shape() -> None:
    kwargs = build_fastapi_kwargs()
    assert kwargs["title"] == APP_TITLE
    assert "续聊" in kwargs["description"]
    assert kwargs["openapi_tags"] is OPENAPI_TAGS or kwargs["openapi_tags"] == OPENAPI_TAGS
    assert kwargs["servers"] is SERVERS or kwargs["servers"] == SERVERS
    tag_names = {t["name"] for t in kwargs["openapi_tags"]}
    assert {"meta", "chat", "sessions"} <= tag_names
    urls = {s["url"] for s in kwargs["servers"]}
    assert "http://127.0.0.1:8000" in urls


def test_create_app_uses_openapi_meta() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == APP_TITLE
    assert app.version == SERVICE_VERSION
    assert app.description and "续聊" in app.description
    spec = app.openapi()
    assert spec["info"]["title"] == APP_TITLE
    assert "续聊" in (spec["info"].get("description") or "")
    tag_names = {t["name"] for t in (spec.get("tags") or [])}
    assert {"meta", "chat", "sessions"} <= tag_names
    server_urls = {s.get("url") for s in (spec.get("servers") or [])}
    assert "http://127.0.0.1:8000" in server_urls


def test_route_summaries_and_tags() -> None:
    paths = create_app().openapi().get("paths") or {}
    chat = paths["/chat"]["post"]
    stream = paths["/chat/stream"]["post"]
    sessions = paths["/sessions/{session_id}"]["get"]
    health = paths["/health"]["get"]

    assert chat.get("summary")
    assert stream.get("summary")
    assert sessions.get("summary")
    assert health.get("summary")

    assert "chat" in (chat.get("tags") or [])
    assert "chat" in (stream.get("tags") or [])
    assert "sessions" in (sessions.get("tags") or [])
    assert "meta" in (health.get("tags") or [])


def test_sessions_documents_404() -> None:
    op = create_app().openapi()["paths"]["/sessions/{session_id}"]["get"]
    responses = op.get("responses") or {}
    assert "404" in responses


def test_chat_request_message_has_description_and_example() -> None:
    schema = _message_schema(create_app().openapi())
    props = schema.get("properties") or {}
    message = props.get("message") or {}
    assert message.get("description")
    # Pydantic v2 / OpenAPI 3 可能把示例放在 examples 列表或顶层 example
    has_example = (
        "example" in message
        or "examples" in message
        or bool(schema.get("examples"))
    )
    assert has_example
    # 若有单字段 example，优先断言含 hello；否则看 examples 列表
    if "example" in message:
        assert "hello" in str(message["example"]).lower()
    elif "examples" in message:
        blob = json.dumps(message["examples"], ensure_ascii=False).lower()
        assert "hello" in blob
    else:
        blob = json.dumps(schema.get("examples"), ensure_ascii=False).lower()
        assert "hello" in blob


def test_chat_multi_turn_regression() -> None:
    store = InMemorySessionStore()
    client = TestClient(create_app(store))
    first = client.post("/chat", json={"message": "hi"})
    assert first.status_code == 200
    sid = first.json()["session_id"]
    second = client.post("/chat", json={"message": "yo", "session_id": sid})
    assert second.json()["reply"] == "turn=2 | echo: yo"
    hist = client.get(f"/sessions/{sid}")
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) == 4


def test_stream_and_404_regression() -> None:
    store = InMemorySessionStore()
    client = TestClient(create_app(store))
    sid = client.post("/chat", json={"message": "one"}).json()["session_id"]
    resp = client.post(
        "/chat/stream",
        json={"message": "two", "session_id": sid},
    )
    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert events[-1]["type"] == "done"
    assert events[-1]["reply"] == "turn=2 | echo: two"
    assert client.get("/sessions/no-such").status_code == 404


def test_empty_message_422() -> None:
    client = TestClient(create_app())
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_health_version() -> None:
    resp = TestClient(create_app()).get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == SERVICE_NAME
    assert body["version"] == "0.5.0"


def test_chat_request_model_still_validates() -> None:
    req = ChatRequest(message="hello")
    assert req.model == "mock-gpt"
    assert req.session_id is None
