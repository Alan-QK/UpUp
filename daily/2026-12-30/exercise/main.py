"""Day 84 手工入口：demo / routes / serve。"""

from __future__ import annotations

import argparse
import json
import sys


def _client():
    from fastapi.testclient import TestClient

    from app import create_app

    return TestClient(create_app())


def _parse_sse_data_lines(raw: str) -> list[dict]:
    """从 SSE 文本里抽出每条 data: 后的 JSON。"""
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


def cmd_demo() -> int:
    client = _client()

    first = client.post("/chat", json={"message": "hello"})
    sid = first.json()["session_id"]
    second = client.post(
        "/chat",
        json={"message": "again", "session_id": sid},
    )
    history = client.get(f"/sessions/{sid}")
    stream = client.post(
        "/chat/stream",
        json={"message": "stream turn", "session_id": sid},
    )
    missing = client.get("/sessions/does-not-exist")

    print("=== turn 1: POST /chat (no session_id) ===")
    print(json.dumps(first.json(), ensure_ascii=False, indent=2))
    print("status_code:", first.status_code)
    print()
    print("=== turn 2: POST /chat (reuse session_id) ===")
    print(json.dumps(second.json(), ensure_ascii=False, indent=2))
    print("status_code:", second.status_code)
    print()
    print("=== GET /sessions/{id} ===")
    print(json.dumps(history.json(), ensure_ascii=False, indent=2))
    print("status_code:", history.status_code)
    print()
    print("=== POST /chat/stream (same session) ===")
    print(stream.text)
    print("parsed done:", json.dumps(_parse_sse_data_lines(stream.text)[-1], ensure_ascii=False))
    print("status_code:", stream.status_code)
    print()
    print("=== GET unknown session → expect 404 ===")
    print(json.dumps(missing.json(), ensure_ascii=False, indent=2))
    print("status_code:", missing.status_code)
    return 0


def cmd_routes() -> int:
    from app import create_app

    app = create_app()
    print("title:", app.title)
    print("version:", app.version)
    print("routes:")
    for route in app.routes:
        methods = sorted(getattr(route, "methods", []) or [])
        path = getattr(route, "path", None)
        if path and methods:
            print(f"  {','.join(methods):8} {path}")
    print()
    print("OpenAPI paths:", sorted((app.openapi().get("paths") or {}).keys()))
    return 0


def cmd_serve(host: str, port: int) -> int:
    import uvicorn

    from app import create_app

    print(f"Serving on http://{host}:{port}  (docs: http://{host}:{port}/docs)")
    uvicorn.run(create_app(), host=host, port=port, log_level="info")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Day 84 Chat API session store")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="用 TestClient 演示多轮续聊与历史回看")
    sub.add_parser("routes", help="打印路由与 OpenAPI paths")

    p_serve = sub.add_parser("serve", help="真正启动 uvicorn（可选）")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        return cmd_demo()
    if args.cmd == "routes":
        return cmd_routes()
    if args.cmd == "serve":
        return cmd_serve(args.host, args.port)
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except NotImplementedError as exc:
        print(f"还有 TODO 未完成: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
