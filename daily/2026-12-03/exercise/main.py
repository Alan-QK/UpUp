"""Day 76 入口：HITL 发布审批演示。"""

from __future__ import annotations

import argparse

from hitl_gate import (
    DECISION_APPROVE,
    DECISION_REJECT,
    DECISION_REQUEST_CHANGES,
    DECISION_TIMEOUT,
    RISK_HIGH,
    RISK_LOW,
    RISK_MEDIUM,
    ApprovalDecision,
    PublishPolicy,
    ReleasePacket,
    ScriptedApprover,
    render_hitl_report,
    render_trace,
    run_demo_suite,
    run_publish_pipeline,
    summarize_result,
)


def _sample_body() -> str:
    return (
        "本文总结多智能体发布前人工确认的最小闭环。\n\n"
        "## 来源\n"
        "- day76-hitl\n"
        "- research-crew-notes\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 76 · HITL 审批节点")
    parser.add_argument("--demo", action="store_true", help="跑四条演示包")
    parser.add_argument("--report", action="store_true", help="输出学习报告")
    parser.add_argument(
        "--branch",
        choices=("low", "approve", "reject", "changes", "timeout", "abort"),
        help="单分支演示",
    )
    parser.add_argument("--trace", action="store_true", help="打印 trace")
    args = parser.parse_args()

    if args.report:
        print(render_hitl_report())
        return

    if args.branch:
        body = _sample_body()
        if args.branch == "low":
            packet = ReleasePacket("低风险内部笔记同步", body, RISK_LOW)
            hook = ScriptedApprover()
        elif args.branch == "approve":
            packet = ReleasePacket("对外博客：HITL 节点说明", body, RISK_MEDIUM)
            hook = ScriptedApprover(
                decisions=[ApprovalDecision(DECISION_APPROVE, note="ok")]
            )
        elif args.branch == "reject":
            packet = ReleasePacket("正式发布：产品变更公告", body, RISK_HIGH)
            hook = ScriptedApprover(
                decisions=[ApprovalDecision(DECISION_REJECT, note="口径未齐")]
            )
        elif args.branch == "changes":
            packet = ReleasePacket("对外博客：需要改稿", body, RISK_MEDIUM)
            hook = ScriptedApprover(
                decisions=[
                    ApprovalDecision(DECISION_REQUEST_CHANGES, note="补数据")
                ]
            )
        elif args.branch == "timeout":
            packet = ReleasePacket("对外博客：审批超时", body, RISK_MEDIUM)
            hook = ScriptedApprover(decisions=[])
        else:  # abort
            packet = ReleasePacket(
                "残缺草稿示例",
                "故意缺少来源小节的残缺草稿，用来演示自动审校失败。"
                + ("说明。" * 6),
                RISK_MEDIUM,
            )
            hook = ScriptedApprover(
                decisions=[ApprovalDecision(DECISION_APPROVE, note="unused")]
            )

        result = run_publish_pipeline(packet, hook, policy=PublishPolicy())
        sm = summarize_result(result)
        print(
            f"branch={args.branch} status={sm['status']} "
            f"hitl={sm['hitl_required']} decision={sm['decision'] or '-'}"
        )
        if args.trace:
            print("--- trace ---")
            print(render_trace(result.trace))
        return

    results = run_demo_suite()
    print(f"演示 {len(results)} 条发布包")
    for result in results:
        sm = summarize_result(result)
        print(
            f"- [{sm['risk']}] {sm['title']}: status={sm['status']} "
            f"hitl={sm['hitl_required']} decision={sm['decision'] or '-'}"
        )
        if args.trace:
            print(render_trace(result.trace))
            print("-" * 40)

    if not any((args.demo, args.report, args.branch)):
        # 默认等同 --demo
        pass


if __name__ == "__main__":
    main()
