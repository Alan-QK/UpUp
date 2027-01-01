"""Day 76 测试：HITL 审批节点（发布前人工确认）。"""

from __future__ import annotations

import pytest

from hitl_gate import (
    DECISION_APPROVE,
    DECISION_REJECT,
    DECISION_REQUEST_CHANGES,
    DECISION_TIMEOUT,
    MIN_BODY_LEN,
    MIN_SOURCE_SECTION,
    MIN_TITLE_LEN,
    REQUIRED_REPORT_SECTIONS,
    RISK_HIGH,
    RISK_LOW,
    RISK_MEDIUM,
    STATUS_ABORTED,
    STATUS_NEEDS_CHANGES,
    STATUS_PUBLISHED,
    STATUS_REJECTED,
    STATUS_TIMED_OUT,
    ApprovalDecision,
    ApprovalRequest,
    PublishPolicy,
    ReleasePacket,
    ScriptedApprover,
    apply_decision,
    auto_review,
    build_demo_packets,
    preview,
    render_hitl_report,
    render_trace,
    run_demo_suite,
    run_publish_pipeline,
    summarize_result,
)


def _good_body(extra: str = "") -> str:
    return (
        "本文总结多智能体发布前人工确认的最小闭环，用于本地单测。\n\n"
        f"{MIN_SOURCE_SECTION}\n"
        "- day76-hitl\n"
        f"{extra}"
    )


def test_packet_validation_and_preview() -> None:
    with pytest.raises(ValueError):
        ReleasePacket(title="ab", body=_good_body(), risk=RISK_LOW)
    with pytest.raises(ValueError):
        ReleasePacket(
            title="合法标题",
            body="x" * (MIN_BODY_LEN - 1),
            risk=RISK_LOW,
        )
    with pytest.raises(ValueError):
        ReleasePacket(title="合法标题", body=_good_body(), risk="critical")
    assert len("abcd") >= MIN_TITLE_LEN
    assert preview("a" * 60).endswith("…")


def test_auto_review_rules() -> None:
    ok_packet = ReleasePacket(
        title="正式发布：变更公告",
        body=_good_body(),
        risk=RISK_HIGH,
    )
    assert auto_review(ok_packet).ok is True

    missing_source = ReleasePacket(
        title="缺来源的中风险稿",
        body="没有来源小节的正文。" + ("补充说明。" * 8),
        risk=RISK_MEDIUM,
    )
    bad = auto_review(missing_source)
    assert bad.ok is False
    assert any(MIN_SOURCE_SECTION in r for r in bad.reasons)

    high_bad_title = ReleasePacket(
        title="随便写点东西对外同步",
        body=_good_body(),
        risk=RISK_HIGH,
    )
    high_review = auto_review(high_bad_title)
    assert high_review.ok is False
    assert any("high risk" in r for r in high_review.reasons)


def test_policy_needs_hitl() -> None:
    default = PublishPolicy()
    assert default.needs_hitl(RISK_LOW) is False
    assert default.needs_hitl(RISK_MEDIUM) is True
    assert default.needs_hitl(RISK_HIGH) is True

    strict = PublishPolicy(require_hitl=frozenset({RISK_LOW, RISK_MEDIUM, RISK_HIGH}))
    assert strict.needs_hitl(RISK_LOW) is True

    no_auto = PublishPolicy(
        require_hitl=frozenset({RISK_MEDIUM, RISK_HIGH}),
        auto_publish_low=False,
    )
    assert no_auto.needs_hitl(RISK_LOW) is True

    with pytest.raises(ValueError):
        default.needs_hitl("critical")


def test_apply_decision_mapping() -> None:
    assert apply_decision(ApprovalDecision(DECISION_APPROVE)) == STATUS_PUBLISHED
    assert apply_decision(ApprovalDecision(DECISION_REJECT)) == STATUS_REJECTED
    assert (
        apply_decision(ApprovalDecision(DECISION_REQUEST_CHANGES))
        == STATUS_NEEDS_CHANGES
    )
    assert apply_decision(ApprovalDecision(DECISION_TIMEOUT)) == STATUS_TIMED_OUT
    with pytest.raises(ValueError):
        ApprovalDecision("maybe")


def test_scripted_approver_queue_and_timeout() -> None:
    hook = ScriptedApprover(
        decisions=[ApprovalDecision(DECISION_APPROVE, note="ok")]
    )
    req = ApprovalRequest(
        packet_title="t",
        risk=RISK_MEDIUM,
        summary="s",
        reason="r",
    )
    first = hook.decide(req)
    assert first.decision == DECISION_APPROVE
    second = hook.decide(req)
    assert second.decision == DECISION_TIMEOUT
    assert hook.call_count == 2


def test_pipeline_low_auto_publish() -> None:
    packet = ReleasePacket(
        title="低风险内部笔记同步",
        body=_good_body(),
        risk=RISK_LOW,
    )
    hook = ScriptedApprover(
        decisions=[ApprovalDecision(DECISION_REJECT, note="should not call")]
    )
    result = run_publish_pipeline(packet, hook)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_PUBLISHED
    assert sm["hitl_required"] is False
    assert sm["published"] is True
    assert hook.call_count == 0
    assert sm["trace_actions"] == [
        "intake",
        "auto_review_pass",
        "auto_publish",
        "done",
    ]


def test_pipeline_medium_approve_and_high_reject() -> None:
    body = _good_body("补充对外说明。\n")
    medium = ReleasePacket(title="对外博客：HITL 节点说明", body=body, risk=RISK_MEDIUM)
    high = ReleasePacket(title="正式发布：产品变更公告", body=body, risk=RISK_HIGH)
    hook = ScriptedApprover(
        decisions=[
            ApprovalDecision(DECISION_APPROVE, note="pass"),
            ApprovalDecision(DECISION_REJECT, note="block"),
        ]
    )

    mid = run_publish_pipeline(medium, hook)
    assert mid.status == STATUS_PUBLISHED
    assert mid.hitl_required is True
    assert mid.published_body == body
    assert mid.approvals[0].decision.decision == DECISION_APPROVE
    assert "pending_hitl" in summarize_result(mid)["trace_actions"]
    assert "publish" in summarize_result(mid)["trace_actions"]

    hi = run_publish_pipeline(high, hook)
    assert hi.status == STATUS_REJECTED
    assert hi.published_body == ""
    assert hi.approvals[0].decision.decision == DECISION_REJECT
    assert "publish" not in summarize_result(hi)["trace_actions"]


def test_pipeline_request_changes_and_timeout() -> None:
    packet = ReleasePacket(
        title="对外博客：需要改稿",
        body=_good_body(),
        risk=RISK_MEDIUM,
    )
    changes = run_publish_pipeline(
        packet,
        ScriptedApprover(
            decisions=[ApprovalDecision(DECISION_REQUEST_CHANGES, note="补数据")]
        ),
    )
    assert changes.status == STATUS_NEEDS_CHANGES
    assert changes.published_body == ""

    timed = run_publish_pipeline(packet, ScriptedApprover(decisions=[]))
    assert timed.status == STATUS_TIMED_OUT


def test_pipeline_auto_review_abort_skips_hitl() -> None:
    packet = ReleasePacket(
        title="残缺草稿示例",
        body="故意缺少来源小节的残缺草稿，用来演示自动审校失败。" + ("说明。" * 6),
        risk=RISK_MEDIUM,
    )
    hook = ScriptedApprover(
        decisions=[ApprovalDecision(DECISION_APPROVE, note="unused")]
    )
    result = run_publish_pipeline(packet, hook)
    assert result.status == STATUS_ABORTED
    assert result.hitl_required is False
    assert hook.call_count == 0
    assert summarize_result(result)["trace_actions"] == [
        "intake",
        "auto_review_fail",
        "abort",
    ]


def test_demo_suite_and_report() -> None:
    packets = build_demo_packets()
    assert len(packets) == 4
    results = run_demo_suite()
    assert len(results) == 4
    statuses = [r.status for r in results]
    assert statuses[0] == STATUS_PUBLISHED  # low auto
    assert statuses[1] == STATUS_PUBLISHED  # medium approve
    assert statuses[2] == STATUS_REJECTED  # high reject
    assert statuses[3] == STATUS_ABORTED  # auto fail

    report = render_hitl_report(results)
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 77" in report

    trace_text = render_trace(results[1].trace)
    assert "pending_hitl" in trace_text
