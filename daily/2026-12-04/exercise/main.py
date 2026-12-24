"""Day 77 入口：循环与冲突检测演示。"""

from __future__ import annotations

import argparse

from loop_guard import (
    GuardConfig,
    build_demo_cases,
    render_loop_report,
    render_trace,
    run_demo_suite,
    run_guarded_session,
    summarize_result,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 77 · 循环与冲突检测")
    parser.add_argument("--demo", action="store_true", help="跑五条演示用例")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument(
        "--case",
        choices=(
            "happy",
            "exact_repeat",
            "frequency",
            "ping_pong",
            "write_conflict",
        ),
        help="单用例演示",
    )
    parser.add_argument(
        "--no-ping-pong",
        action="store_true",
        help="关闭乒乓检测（仅对 --case/--demo 生效）",
    )
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    config = GuardConfig(detect_ping_pong=not args.no_ping_pong)

    if args.report:
        print(render_loop_report(run_demo_suite(config=config)))
        return

    if args.case:
        steps = build_demo_cases()[args.case]
        result = run_guarded_session(steps, config=config)
        sm = summarize_result(result)
        print(
            f"case={args.case} status={sm['status']} "
            f"applied={sm['steps_applied']} violation={sm['violation_kind'] or '-'}"
        )
        if args.trace:
            print("--- trace ---")
            print(render_trace(result.trace))
        return

    results = run_demo_suite(config=config)
    print(f"演示 {len(results)} 条用例")
    for name, result in results.items():
        sm = summarize_result(result)
        print(
            f"- {name}: status={sm['status']} applied={sm['steps_applied']} "
            f"violation={sm['violation_kind'] or '-'}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)

    if not any((args.demo, args.report, args.case)):
        # 默认等同 --demo
        pass


if __name__ == "__main__":
    main()
