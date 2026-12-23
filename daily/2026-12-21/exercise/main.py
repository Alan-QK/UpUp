"""Day 78 入口：多智能体成本控制演示。"""

from __future__ import annotations

import argparse

from cost_budget import (
    BudgetConfig,
    build_demo_cases,
    default_case_configs,
    render_budget_report,
    render_trace,
    run_budgeted_session,
    run_demo_suite,
    summarize_result,
)


def _config_for_case(case: str) -> BudgetConfig:
    overrides = default_case_configs()
    return overrides.get(case, BudgetConfig())


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 78 · 多智能体成本控制")
    parser.add_argument("--demo", action="store_true", help="跑五条演示用例")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument(
        "--case",
        choices=(
            "happy",
            "step_limit",
            "token_limit",
            "cost_limit",
            "amplify",
        ),
        help="单用例演示",
    )
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_budget_report(run_demo_suite()))
        return

    if args.case:
        steps = build_demo_cases()[args.case]
        result = run_budgeted_session(steps, config=_config_for_case(args.case))
        sm = summarize_result(result)
        print(
            f"case={args.case} status={sm['status']} "
            f"steps={sm['steps_charged']} tokens={sm['tokens_charged']} "
            f"cost≈{sm['cost_usd']:.6f} violation={sm['violation_reason'] or '-'}"
        )
        if args.trace:
            print("--- trace ---")
            print(render_trace(result.trace))
        return

    results = run_demo_suite()
    print(f"演示 {len(results)} 条用例")
    for name, result in results.items():
        sm = summarize_result(result)
        print(
            f"- {name}: status={sm['status']} steps={sm['steps_charged']} "
            f"tokens={sm['tokens_charged']} cost≈{sm['cost_usd']:.6f} "
            f"violation={sm['violation_reason'] or '-'}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)

    if not any((args.demo, args.report, args.case)):
        # 默认等同 --demo
        pass


if __name__ == "__main__":
    main()
