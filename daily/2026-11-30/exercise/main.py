"""Day 73 入口：主管-工人模式演示。"""

from __future__ import annotations

import argparse

from supervisor import (
    build_demo_tasks,
    dispatch,
    render_supervisor_report,
    render_trace,
    summarize_dispatch,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 73 · Supervisor 路由分派")
    parser.add_argument("--demo", action="store_true", help="批量跑六条演示任务")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument("--task", type=str, default="", help="单任务调度")
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_supervisor_report())
        return

    if args.task.strip():
        result = dispatch(args.task)
        sm = summarize_dispatch(result)
        print(f"task={sm['task']}")
        print(f"kind={sm['kind']} status={sm['status']} worker={sm['worker']}")
        print("--- trace ---")
        print(render_trace(result.trace))
        if result.work is not None:
            print("--- work ---")
            print(result.work.summary)
            for item in result.work.artifacts:
                print(f"- {item}")
        return

    tasks = build_demo_tasks()
    print(f"演示 {len(tasks)} 条任务分派")
    for task in tasks:
        result = dispatch(task)
        sm = summarize_dispatch(result)
        print(
            f"- {sm['task_id']}: kind={sm['kind']} status={sm['status']} "
            f"actions={sm['trace_actions']}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)


if __name__ == "__main__":
    main()
