"""Day 86 测试：超时原语 + API 504/409 + 流式取消（本地，无外网）。"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import create_app
from chat_engine import EngineHooks, generate_reply, iter_cancellable_events
from health import SERVICE_VERSION
from models import ChatRequest
from reliability import (
    RequestCancelledError,
    TimeoutSettings,
    UpstreamTimeoutError,
    call_with_timeout,
)
from session_store import InMemorySessionStore


def _noop_sleep(_: float) -> None:
    return None


def _parse_sse(raw: str) -> list[dict]:
    events: list[dict] = []
    for block in raw.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[len("data:") :].strip()))
    return events


def test_timeout_settings_rejects_non_positive() -> None:
    with pytest.raises(ValueError):
        TimeoutSettings(chat_timeout_seconds=0)
    with pytest.raises(ValueError):
        TimeoutSettings(tick_seconds=0)


def test_call_with_timeout_success_zero_work() -> None:
    assert call_with_timeout(lambda: 42, work_seconds=0, timeout_seconds=1) == 42


def test_call_with_timeout_success_with_delay_injected_sleep() -> None:
    calls = {"n": 0}

    def work() -> str:
        calls["n"] += 1
        return "ok"

    result = call_with_timeout(
        work,
        work_seconds=0.2,
        timeout_seconds=1.0,
        sleep=_noop_sleep,
        tick_seconds=0.05,
    )
    assert result == "ok"
    assert calls["n"] == 1


def test_call_with_timeout_raises_on_timeout_without_calling_work() -> None:
    called = {"n": 0}

    def work() -> str:
        called["n"] += 1
        return "nope"

    with pytest.raises(UpstreamTimeoutError, match="timeout"):
        call_with_timeout(
            work,
            work_seconds=1.0,
            timeout_seconds=0.1,
            sleep=_noop_sleep,
            tick_seconds=0.05,
        )
    assert called["n"] == 0


def test_call_with_timeout_cancel_before_work() -> None:
    called = {"n": 0}

    def work() -> str:
        called["n"] += 1
        return "nope"

    with pytest.raises(RequestCancelledError, match="cancelled"):
        call_with_timeout(
            work,
            work_seconds=1.0,
            timeout_seconds=2.0,
            is_cancelled=lambda: True,
            sleep=_noop_sleep,
            tick_seconds=0.05,
        )
    assert called["n"] == 0


def test_call_with_timeout_validation() -> None:
    with pytest.raises(ValueError):
        call_with_timeout(lambda: 1, work_seconds=-1, timeout_seconds=1)
    with pytest.raises(ValueError):
        call_with_timeout(lambda: 1, work_seconds=0, timeout_seconds=0)


def test_generate_reply_timeout_does_not_pollute_store() -> None:
    store = InMemorySessionStore()
    settings = TimeoutSettings(chat_timeout_seconds=0.1, tick_seconds=0.05)
    hooks = EngineHooks(forced_delay_seconds=1.0, sleep=_noop_sleep)

    with pytest.raises(UpstreamTimeoutError):
        generate_reply(
            ChatRequest(message="slow"),
            store,
            settings=settings,
            hooks=hooks,
        )

    # 超时前不应创建/写入会话（resolve 也在 work 内）
    assert store._sessions == {}


def test_generate_reply_happy_path() -> None:
    store = InMemorySessionStore()
    settings = TimeoutSettings(chat_timeout_seconds=2.0)
    resp = generate_reply(
        ChatRequest(message="hello"),
        store,
        settings=settings,
        hooks=EngineHooks(forced_delay_seconds=0.0),
    )
    assert resp.reply == "turn=1 | echo: hello"
    assert resp.session_id
    assert len(store.get_messages(resp.session_id)) == 2


def test_iter_cancellable_events_stops() -> None:
    events = [{"type": "delta", "text": "a"}, {"type": "delta", "text": "b"}, {"type": "done"}]
    state = {"n": 0}

    def cancel_after_first() -> bool:
        # 在准备产出第 2 个事件前取消
        return state["n"] >= 1

    out: list[dict] = []
    with pytest.raises(RequestCancelledError, match="stream"):
        for ev in iter_cancellable_events(events, is_cancelled=cancel_after_first):
            out.append(ev)
            state["n"] += 1

    assert out == [{"type": "delta", "text": "a"}]


def test_chat_api_timeout_returns_504() -> None:
    client = TestClient(
        create_app(
            timeout_seconds=0.1,
            forced_delay_seconds=1.0,
            sleep=_noop_sleep,
        )
    )
    resp = client.post("/chat", json={"message": "slow"})
    assert resp.status_code == 504
    assert "timeout" in resp.json()["detail"]


def test_chat_api_cancel_returns_409() -> None:
    client = TestClient(
        create_app(
            timeout_seconds=2.0,
            forced_delay_seconds=1.0,
            sleep=_noop_sleep,
            is_cancelled=lambda: True,
        )
    )
    resp = client.post("/chat", json={"message": "stop"})
    assert resp.status_code == 409
    assert "cancel" in resp.json()["detail"]


def test_chat_api_happy_and_version() -> None:
    client = TestClient(create_app())
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["version"] == SERVICE_VERSION

    resp = client.post("/chat", json={"message": "hello"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"].startswith("turn=1 | echo:")
    sid = body["session_id"]

    again = client.post("/chat", json={"message": "next", "session_id": sid})
    assert again.status_code == 200
    assert again.json()["reply"].startswith("turn=2 |")


def test_stream_timeout_504() -> None:
    client = TestClient(
        create_app(
            timeout_seconds=0.1,
            forced_delay_seconds=1.0,
            sleep=_noop_sleep,
        )
    )
    resp = client.post("/chat/stream", json={"message": "slow"})
    assert resp.status_code == 504


def test_stream_cancel_stops_midway() -> None:
    state = {"seen": 0}

    def cancel_after_one_delta() -> bool:
        return state["seen"] >= 1

    client = TestClient(
        create_app(
            timeout_seconds=2.0,
            forced_delay_seconds=0.0,
            is_cancelled=cancel_after_one_delta,
        )
    )

    # 用 stream 上下文以便边读边更新 seen
    events: list[dict] = []
    with client.stream("POST", "/chat/stream", json={"message": "a b c d"}) as resp:
        assert resp.status_code == 200
        buf = ""
        for chunk in resp.iter_text():
            buf += chunk
            while "\n\n" in buf:
                block, buf = buf.split("\n\n", 1)
                for line in block.splitlines():
                    if line.startswith("data:"):
                        ev = json.loads(line[len("data:") :].strip())
                        events.append(ev)
                        if ev.get("type") == "delta":
                            state["seen"] += 1

    # 应至少收到 1 个 delta，且不应有完整 done（在第二次检查时取消）
    assert any(e.get("type") == "delta" for e in events)
    assert not any(e.get("type") == "done" for e in events)
