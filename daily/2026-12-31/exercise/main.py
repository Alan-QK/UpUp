"""Day 85 手工入口：demo / openapi / routes / serve。"""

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

    print("=== turn 1: POST /chat (no session_id) ===")
    print(json.dumps(first.json(), ensure_ascii=False, indent=2))
    print()
    print("=== turn 2: POST /chat (reuse session_id) ===")
    print(json.dumps(second.json(), ensure_ascii=False, indent=2))
    print()
    print("=== GET /sessions/{id} ===")
    print(json.dumps(history.json(), ensure_ascii=False, indent=2))
    print()
    print("=== POST /chat/stream ===")
    print("done:", json.dumps(_parse_sse_data_lines(stream.text)[-1], ensure_ascii=False))
    return 0


def cmd_openapi() -> int:
    from app import create_app

    spec = create_app().openapi()
    info = spec.get("info") or {}
    print("title:", info.get("title"))
    print("version:", info.get("version"))
    print("servers:", spec.get("servers"))
    print("tags:", [t.get("name") for t in (spec.get("tags") or [])])
    desc = info.get("description") or ""
    print("description_preview:")
    print(desc[:400] + ("..." if len(desc) > 400 else ""))
    print()
    paths = spec.get("paths") or {}
    for path in sorted(paths):
        methods = sorted(paths[path].keys())
        print(f"  {path}: {', '.join(methods)}")
        for method in methods:
            op = paths[path][method]
            print(f"    - summary: {op.get('summary')!r}")
            print(f"      tags: {op.get('tags')}")
            if method == "get" and path.startswith("/sessions"):
                print(f"      responses: {sorted((op.get('responses') or {}).keys())}")
    return 0


def cmd_routes() -> int:
    from app import create_app

    app = create_app()
    print("title:", app.title)
    print("version:", app.version)
    for route in app.routes:
        methods = sorted(getattr(route, "methods", []) or [])
        path = getattr(route, "path", None)
        if path and methods:
            print(f"  {','.join(methods):8} {path}")
    return 0


def cmd_serve(host: str, port: int) -> int:
    import uvicorn

    from app import create_app

    print(f"Serving on http://{host}:{port}  (docs: http://{host}:{port}/docs)")
    uvicorn.run(create_app(), host=host, port=port, log_level="info")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Day 85 OpenAPI polish")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="用 TestClient 演示续聊故事线")
    sub.add_parser("openapi", help="打印 OpenAPI 关键信息（验收文档质量）")
    sub.add_parser("routes", help="打印路由列表")

    p_serve = sub.add_parser("serve", help="启动 uvicorn，打开 /docs 手工点试")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        return cmd_demo()
    if args.cmd == "openapi":
        return cmd_openapi()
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
