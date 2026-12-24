"""Day 80 research-crew tests（纯本地，无网络 / 无 LLM）。"""

from __future__ import annotations

import pytest

from research_crew import (
    DECISION_APPROVE,
    DECISION_REJECT,
    REQUIRED_ACCEPTANCE_KEYS,
    REQUIRED_REPORT_SECTIONS,
    RISK_MEDIUM,
    ROLE_RESEARCHER,
    ROLE_REVIEWER,
    ROLE_WRITER,
    SCENARIOS,
    STATUS_ABORTED_GUARD,
    STATUS_BUDGET_EXCEEDED,
    STATUS_HITL_REJECTED,
    STATUS_PUBLISHED,
    ApprovalDecision,
    BudgetConfig,
    ResearchCrew,
    ScriptedApprover,
    summarize,
)


def test_scenarios_list_complete() -> None:
    assert set(SCENARIOS) == {
        "happy_publish",
        "hitl_reject",
        "loop_abort",
        "budget_abort",
        "revise_once",
    }


def test_happy_publish_full_path() -> None:
    result = ResearchCrew().run_scenario("happy_publish")
    assert result.status == STATUS_PUBLISHED
    assert result.hitl_decision == DECISION_APPROVE
    assert result.published_body
    assert "## 来源" in result.draft
    assert len(result.findings) >= 1
    assert all(f.source_id for f in result.findings)
    roles = {ev.role for ev in result.trace}
    assert ROLE_RESEARCHER in roles
    assert ROLE_WRITER in roles
    assert ROLE_REVIEWER in roles
    assert "goal.posted" in result.bus_topics
    assert "research.done" in result.bus_topics
    assert "publish.done" in result.bus_topics
    assert result.steps_used >= 3
    actions = [ev.action for ev in result.trace]
    assert "hitl_pending" in actions
    assert "publish" in actions


def test_hitl_reject_no_published_body() -> None:
    result = ResearchCrew().run_scenario("hitl_reject")
    assert result.status == STATUS_HITL_REJECTED
    assert result.hitl_decision == DECISION_REJECT
    assert result.published_body == ""
    assert result.draft  # 稿子写了，但没发布
    assert any(ev.action == "hitl_decision" for ev in result.trace)


def test_loop_abort_on_repeat_search() -> None:
    result = ResearchCrew().run_scenario("loop_abort")
    assert result.status == STATUS_ABORTED_GUARD
    assert "exact_repeat" in result.abort_reason
    assert result.published_body == ""
    assert any(ev.action == "loop_trip" for ev in result.trace)


def test_budget_abort_with_tight_limits() -> None:
    result = ResearchCrew().run_scenario("budget_abort")
    assert result.status == STATUS_BUDGET_EXCEEDED
    assert result.abort_reason.startswith("budget:")
    assert any(ev.action == "budget_block" for ev in result.trace)


def test_revise_once_then_publish() -> None:
    result = ResearchCrew().run_scenario("revise_once")
    assert result.status == STATUS_PUBLISHED
    assert result.rounds == 2
    actions = [ev.action for ev in result.trace]
    assert "request_revise" in actions
    assert "revise" in actions


def test_shared_blackboard_and_bus() -> None:
    result = ResearchCrew().run_scenario("happy_publish")
    keys = {a.key for a in result.audit}
    assert "goal" in keys
    assert "findings" in keys
    assert "draft" in keys
    assert "review" in keys
    assert "published_body" in keys
    assert len(result.bus_topics) >= 4


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError, match="unknown scenario"):
        ResearchCrew().run_scenario("not_a_real_one")


def test_empty_goal_raises() -> None:
    with pytest.raises(ValueError, match="too short"):
        ResearchCrew().run("  ab  ")


def test_acceptance_checklist_and_report() -> None:
    crew = ResearchCrew()
    checklist = crew.acceptance_checklist()
    assert set(checklist) == set(REQUIRED_ACCEPTANCE_KEYS)
    assert all(checklist.values()), checklist
    report = crew.render_acceptance_report()
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report


def test_summarize_keys() -> None:
    result = ResearchCrew().run_scenario("happy_publish")
    sm = summarize(result)
    for key in ("goal", "status", "rounds", "hitl", "steps", "actions"):
        assert key in sm


def test_custom_approver_and_budget() -> None:
    crew = ResearchCrew(
        budget=BudgetConfig(max_steps=20, max_tokens=20000, max_cost_usd=1.0),
        approver=ScriptedApprover(
            [ApprovalDecision(DECISION_APPROVE, note="custom")]
        ),
        risk=RISK_MEDIUM,
    )
    result = crew.run("发布门与预算托底要点")
    assert result.status == STATUS_PUBLISHED
    assert result.hitl_decision == DECISION_APPROVE
