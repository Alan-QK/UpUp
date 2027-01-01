"""Day 86 手工入口：demo / timeout / routes / serve。"""

from __future__ import annotations

import argparse
import json
import sys


def _parse_sse_data_lines(raw: str) -> list[dict]:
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
    from fastapi.testclient import TestClient

    from app import create_app

    client = TestClient(create_app(timeout_seconds=2.0, forced_delay_seconds=0.0))
    first = client.post("/chat", json={"message": "hello"})
    sid = first.json()["session_id"]
    second = client.post("/chat", json={"message": "again", "session_id": sid})
    stream = client.post("/chat/stream", json={"message": "stream", "session_id": sid})

    print("=== turn 1 ===")
    print(json.dumps(first.json(), ensure_ascii=False, indent=2))
    print("=== turn 2 ===")
    print(json.dumps(second.json(), ensure_ascii=False, indent=2))
    print("=== stream done ===")
    print(json.dumps(_parse_sse_data_lines(stream.text)[-1], ensure_ascii=False, indent=2))
    return 0


def cmd_timeout() -> int:
    from fastapi.testclient import TestClient

    from app import create_app

    # sleep 注入为空操作：不必真等，逻辑上 delay > timeout 即触发 504
    client = TestClient(
        create_app(
            timeout_seconds=0.1,
            forced_delay_seconds=1.0,
            sleep=lambda _: None,
        )
    )
    resp = client.post("/chat", json={"message": "too-slow"})
    print("status:", resp.status_code)
    print("body:", json.dumps(resp.json(), ensure_ascii=False, indent=2))
    return 0 if resp.status_code == 504 else 1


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
    parser = argparse.ArgumentParser(description="Day 86 timeout & cancel")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="正常续聊 + 流式演示")
    sub.add_parser("timeout", help="制造上游超时并打印 504")
    sub.add_parser("routes", help="打印路由")
    p_serve = sub.add_parser("serve", help="启动 uvicorn")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        return cmd_demo()
    if args.cmd == "timeout":
        return cmd_timeout()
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
