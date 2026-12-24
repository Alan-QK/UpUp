"""Day 80 手工运行入口：research-crew 演示 / 场景 / 验收报告。"""

from __future__ import annotations

import argparse

from research_crew import SCENARIOS, ResearchCrew, render_trace, summarize


def cmd_demo(_: argparse.Namespace) -> None:
    crew = ResearchCrew()
    for name in ("happy_publish", "loop_abort", "hitl_reject"):
        print(f"\n### scenario: {name}")
        result = ResearchCrew().run_scenario(name)
        sm = summarize(result)
        print(
            f"status={sm['status']} hitl={sm['hitl']} "
            f"steps={sm['steps']} abort={sm['abort']!r}"
        )
        print(render_trace(result))


def cmd_scenario(args: argparse.Namespace) -> None:
    result = ResearchCrew().run_scenario(args.name)
    sm = summarize(result)
    print(f"status={sm['status']} rounds={sm['rounds']} hitl={sm['hitl']}")
    print(f"steps={sm['steps']} tokens={sm['tokens']} cost={sm['cost_usd']}")
    print(f"abort={sm['abort']!r}")
    print("--- trace ---")
    print(render_trace(result))


def cmd_report(_: argparse.Namespace) -> None:
    crew = ResearchCrew()
    print(crew.render_acceptance_report(), end="")
    checklist = crew.acceptance_checklist()
    if all(checklist.values()):
        print("ok — Day 80：验收清单全部 PASS。")
    else:
        failed = [k for k, v in checklist.items() if not v]
        print(f"check — Day 80：未通过项：{', '.join(failed)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 80 research-crew milestone")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_demo = sub.add_parser("demo", help="跑 3 个代表性场景")
    p_demo.set_defaults(func=cmd_demo)

    p_sc = sub.add_parser("scenario", help="跑单个场景")
    p_sc.add_argument("name", choices=SCENARIOS)
    p_sc.set_defaults(func=cmd_scenario)

    p_report = sub.add_parser("report", help="打印验收报告")
    p_report.set_defaults(func=cmd_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
