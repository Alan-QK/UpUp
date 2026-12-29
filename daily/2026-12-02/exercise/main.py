"""Day 75 入口：三角色协作周挑战演示。"""

from __future__ import annotations

import argparse

from research_crew import (
    build_demo_goals,
    render_crew_report,
    render_trace,
    run_crew,
    summarize_crew,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 75 · 三角色协作周挑战")
    parser.add_argument("--demo", action="store_true", help="批量跑四条演示目标")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument("--goal", type=str, default="", help="单目标协作")
    parser.add_argument(
        "--revise-demo",
        action="store_true",
        help="首轮弱稿，演示审校打回后改稿",
    )
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_crew_report())
        return

    if args.revise_demo:
        result = run_crew(
            "对比向量数据库选型要点",
            force_first_revise=True,
            max_rounds=2,
        )
        sm = summarize_crew(result)
        print(
            f"goal={sm['goal']} status={sm['status']} rounds={sm['rounds']} "
            f"verdict={sm['verdict']}"
        )
        print("--- trace ---")
        print(render_trace(result.trace))
        print("--- draft ---")
        print(result.draft)
        print("--- review ---")
        print(result.review)
        return

    if args.goal.strip():
        result = run_crew(args.goal)
        sm = summarize_crew(result)
        print(f"goal={sm['goal']}")
        print(
            f"status={sm['status']} rounds={sm['rounds']} verdict={sm['verdict']} "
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
        result = run_crew(goal)
        sm = summarize_crew(result)
        print(
            f"- {sm['goal']}: status={sm['status']} "
            f"actions={sm['trace_actions']}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)


if __name__ == "__main__":
    main()
