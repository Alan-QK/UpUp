"""Day 78 测试：多智能体成本控制。"""

from __future__ import annotations

import pytest

from cost_budget import (
    DEFAULT_MAX_COST_USD,
    DEFAULT_MAX_STEPS,
    DEFAULT_MAX_TOKENS,
    REASON_COST,
    REASON_STEPS,
    REASON_TOKENS,
    REQUIRED_REPORT_SECTIONS,
    STATUS_BUDGET_EXCEEDED,
    STATUS_OK,
    BudgetConfig,
    BudgetLedger,
    LlmCharge,
    ToolCharge,
    build_demo_cases,
    charge,
    default_case_configs,
    estimate_event,
    estimate_llm_cost_usd,
    estimate_llm_tokens,
    render_budget_report,
    render_trace,
    run_budgeted_session,
    run_demo_suite,
    summarize_result,
    usd_to_micros,
    would_exceed,
)


def test_validation_and_estimate() -> None:
    event = LlmCharge("researcher", 1000, 500)
    config = BudgetConfig()
    assert estimate_llm_tokens(event) == 1500
    cost = estimate_llm_cost_usd(event, config)
    assert cost == pytest.approx(1000 / 1000 * config.input_per_1k + 500 / 1000 * config.output_per_1k)
    steps, tokens, cost2 = estimate_event(event, config)
    assert steps == 1 and tokens == 1500 and cost2 == pytest.approx(cost)
    assert estimate_event(ToolCharge("r", "search"), config) == (1, 0, 0.0)

    with pytest.raises(ValueError):
        LlmCharge("", 1, 1)
    with pytest.raises(ValueError):
        LlmCharge("r", -1, 0)
    with pytest.raises(ValueError):
        ToolCharge("r", "")
    with pytest.raises(ValueError):
        BudgetConfig(max_steps=0)
    assert usd_to_micros(0.02) == 20_000


def test_would_exceed_priority_steps_then_tokens_then_cost() -> None:
    # 同时会爆 steps 与 tokens 时，只报 steps
    ledger = BudgetLedger(steps_used=2, tokens_used=5900, cost_usd=0.0)
    config = BudgetConfig(max_steps=3, max_tokens=6000, max_cost_usd=1.0)
    event = LlmCharge("writer", 200, 50)  # +1 step → 3 ok? wait 2+1=3 not > 3
    # make steps exceed: used=3, delta=1 → 4 > 3
    ledger.steps_used = 3
    hit = would_exceed(ledger, event, config, step_index=0)
    assert hit is not None and hit.reason == REASON_STEPS

    # steps ok，tokens 爆
    ledger = BudgetLedger(steps_used=0, tokens_used=5500, cost_usd=0.0)
    config = BudgetConfig(max_steps=10, max_tokens=6000, max_cost_usd=1.0)
    hit = would_exceed(ledger, LlmCharge("r", 400, 200), config, step_index=1)
    assert hit is not None and hit.reason == REASON_TOKENS

    # steps/tokens ok，cost 爆
    ledger = BudgetLedger(steps_used=0, tokens_used=0, cost_usd=0.009)
    config = BudgetConfig(
        max_steps=10,
        max_tokens=50_000,
        max_cost_usd=0.01,
        input_per_1k=0.005,
        output_per_1k=0.015,
    )
    hit = would_exceed(ledger, LlmCharge("r", 400, 400), config, step_index=2)
    assert hit is not None and hit.reason == REASON_COST


def test_charge_does_not_mutate_on_violation() -> None:
    ledger = BudgetLedger()
    config = BudgetConfig(max_steps=1, max_tokens=50_000, max_cost_usd=1.0)
    assert charge(ledger, LlmCharge("r", 10, 10), config, step_index=0) is None
    assert ledger.steps_used == 1
    assert ledger.per_agent["r"].steps == 1

    before_steps = ledger.steps_used
    before_tokens = ledger.tokens_used
    hit = charge(ledger, ToolCharge("r", "search"), config, step_index=1)
    assert hit is not None and hit.reason == REASON_STEPS
    assert ledger.steps_used == before_steps
    assert ledger.tokens_used == before_tokens


def test_session_happy_path() -> None:
    steps = build_demo_cases()["happy"]
    result = run_budgeted_session(steps)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_OK
    assert sm["steps_charged"] == len(steps)
    assert sm["violation_reason"] == ""
    assert sm["trace_actions"][0] == "start"
    assert sm["trace_actions"][-1] == "done"
    assert set(sm["agents"]) == {"researcher", "writer", "reviewer"}
    # 3 LLM + 2 tool
    assert result.tokens_charged == (400 + 200) + (500 + 300) + (300 + 100)


def test_session_step_limit() -> None:
    steps = build_demo_cases()["step_limit"]
    config = default_case_configs()["step_limit"]
    result = run_budgeted_session(steps, config=config)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_BUDGET_EXCEEDED
    assert sm["violation_reason"] == REASON_STEPS
    assert sm["steps_charged"] == 3  # 第 4 步未入账
    assert "budget_trip" in sm["trace_actions"]
    assert sm["trace_actions"][-1] == "abort"


def test_session_token_limit() -> None:
    steps = build_demo_cases()["token_limit"]
    result = run_budgeted_session(steps)  # 默认 max_tokens=6000
    sm = summarize_result(result)
    assert sm["status"] == STATUS_BUDGET_EXCEEDED
    assert sm["violation_reason"] == REASON_TOKENS
    # 前两步：3000 + 2400 = 5400；第三步 1800 会爆
    assert sm["steps_charged"] == 2
    assert sm["tokens_charged"] == 3000 + 2400


def test_session_cost_limit() -> None:
    steps = build_demo_cases()["cost_limit"]
    config = default_case_configs()["cost_limit"]
    result = run_budgeted_session(steps, config=config)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_BUDGET_EXCEEDED
    assert sm["violation_reason"] == REASON_COST
    # 首笔 400+400 @ 紧单价 ≈ $0.008；第二笔再加会超过 $0.01
    assert sm["steps_charged"] == 1
    assert result.cost_usd <= config.max_cost_usd + 1e-9
    assert result.cost_usd == pytest.approx(0.008)


def test_amplify_multi_agent_usage() -> None:
    steps = build_demo_cases()["amplify"]
    result = run_budgeted_session(steps)
    assert result.status == STATUS_OK
    assert set(result.per_agent) == {"researcher", "writer", "reviewer"}
    for agent in ("researcher", "writer", "reviewer"):
        assert result.per_agent[agent].steps == 2  # 1 llm + 1 tool
        assert result.per_agent[agent].tokens == 800
    # 放大：三角色合计 token = 单角色 × 3
    assert result.tokens_charged == 800 * 3


def test_demo_suite_and_report() -> None:
    cases = build_demo_cases()
    assert set(cases) == {
        "happy",
        "step_limit",
        "token_limit",
        "cost_limit",
        "amplify",
    }
    results = run_demo_suite()
    assert results["happy"].status == STATUS_OK
    assert results["step_limit"].violations[0].reason == REASON_STEPS
    assert results["token_limit"].violations[0].reason == REASON_TOKENS
    assert results["cost_limit"].violations[0].reason == REASON_COST
    assert results["amplify"].status == STATUS_OK

    report = render_budget_report(results)
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 79" in report
    assert DEFAULT_MAX_STEPS >= 1
    assert DEFAULT_MAX_TOKENS >= 1
    assert DEFAULT_MAX_COST_USD > 0

    trace_text = render_trace(results["happy"].trace)
    assert "llm_ok" in trace_text or "tool_ok" in trace_text
