"""Day 79 入口：演示脚本与样例任务。"""

from __future__ import annotations

import argparse

from demo_script import (
    TASK_GUARDED_ID,
    TASK_HAPPY_ID,
    render_cue_card,
    render_demo_script,
    render_learning_report,
    render_trace,
    run_demo_suite,
    run_sample_task,
    summarize_result,
    total_demo_duration,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 79 · 演示脚本与样例任务")
    parser.add_argument("--demo", action="store_true", help="跑两条样例任务")
    parser.add_argument("--script", action="store_true", help="打印完整演示脚本")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument(
        "--case",
        choices=(TASK_HAPPY_ID, TASK_GUARDED_ID),
        help="单条样例",
    )
    parser.add_argument("--cue", action="store_true", help="打印提词卡（配合 --case）")
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_learning_report(run_demo_suite()))
        return

    if args.script:
        print(render_demo_script(run_demo_suite()))
        return

    if args.case:
        result = run_sample_task(args.case)
        sm = summarize_result(result)
        print(
            f"case={args.case} status={sm['status']} "
            f"beats={sm['beat_count']} duration={sm['duration_sec']}s "
            f"features={','.join(sm['features'])}"  # type: ignore[arg-type]
        )
        if args.cue:
            print("--- cue card ---")
            print(render_cue_card(result))
        if args.trace:
            print("--- trace ---")
            print(render_trace(result))
        return

    results = run_demo_suite()
    total = total_demo_duration(results)
    print(f"演示 {len(results)} 条样例，合计约 {total}s")
    for name, result in results.items():
        sm = summarize_result(result)
        print(
            f"- {name}: status={sm['status']} beats={sm['beat_count']} "
            f"duration={sm['duration_sec']}s features={','.join(sm['features'])}"  # type: ignore[arg-type]
        )
        if args.trace:
            print(render_trace(result))
            print("-" * 40)


if __name__ == "__main__":
    main()
