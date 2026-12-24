"""Day 74 入口：共享黑板 / 消息总线演示。"""

from __future__ import annotations

import argparse

from blackboard import (
    build_demo_goals,
    render_blackboard_report,
    render_trace,
    run_collaboration,
    summarize_collaboration,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 74 · 黑板与消息总线")
    parser.add_argument("--demo", action="store_true", help="批量跑四条演示目标")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument("--goal", type=str, default="", help="单目标协作")
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_blackboard_report())
        return

    if args.goal.strip():
        result = run_collaboration(args.goal)
        sm = summarize_collaboration(result)
        print(f"goal={sm['goal']}")
        print(
            f"status={sm['status']} verdict={sm['verdict']} "
            f"findings={sm['findings_count']} draft_len={sm['draft_len']}"
        )
        print("--- trace ---")
        print(render_trace(result.trace))
        print("--- draft ---")
        print(result.draft)
        print("--- review ---")
        print(result.review)
        return

    goals = build_demo_goals()
    print(f"演示 {len(goals)} 条目标协作")
    for goal in goals:
        result = run_collaboration(goal)
        sm = summarize_collaboration(result)
        print(
            f"- {sm['goal']}: verdict={sm['verdict']} "
            f"actions={sm['trace_actions']}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)


if __name__ == "__main__":
    main()
