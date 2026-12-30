"""Day 83 手工入口：demo / routes / serve。"""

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

    chat = client.post(
        "/chat",
        json={"message": "hello", "session_id": "demo-1", "model": "mock-gpt"},
    )
    stream = client.post(
        "/chat/stream",
        json={"message": "hello", "session_id": "demo-1", "model": "mock-gpt"},
    )
    bad = client.post("/chat/stream", json={"message": ""})

    print("=== POST /chat (non-stream) ===")
    print(json.dumps(chat.json(), ensure_ascii=False, indent=2))
    print("status_code:", chat.status_code)
    print()
    print("=== POST /chat/stream (raw SSE) ===")
    print(stream.text)
    print("status_code:", stream.status_code)
    print("content-type:", stream.headers.get("content-type"))
    print()
    print("=== parsed SSE events ===")
    print(json.dumps(_parse_sse_data_lines(stream.text), ensure_ascii=False, indent=2))
    print()
    print("=== POST /chat/stream (empty message → expect 422) ===")
    print(json.dumps(bad.json(), ensure_ascii=False, indent=2))
    print("status_code:", bad.status_code)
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
    parser = argparse.ArgumentParser(description="Day 83 Chat API SSE (/chat/stream)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="用 TestClient 离线打 /chat 与 /chat/stream")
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
