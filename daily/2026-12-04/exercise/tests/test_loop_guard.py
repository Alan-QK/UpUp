"""Day 77 测试：循环与冲突检测。"""

from __future__ import annotations

import pytest

from loop_guard import (
    DEFAULT_MAX_CONSECUTIVE,
    DEFAULT_MAX_SAME_IN_WINDOW,
    DEFAULT_PING_PONG_MIN_TURNS,
    DEFAULT_WINDOW_SIZE,
    REQUIRED_REPORT_SECTIONS,
    STATUS_ABORTED,
    STATUS_OK,
    VIOLATION_EXACT_REPEAT,
    VIOLATION_FREQUENCY,
    VIOLATION_PING_PONG,
    VIOLATION_WRITE_CONFLICT,
    GuardConfig,
    GuardState,
    ToolCall,
    WriteOp,
    apply_tool_call,
    apply_write,
    build_demo_cases,
    check_exact_repeat,
    check_frequency,
    check_ping_pong,
    check_write_conflict,
    preview,
    render_loop_report,
    render_trace,
    run_demo_suite,
    run_guarded_session,
    summarize_result,
)


def test_tool_call_fingerprint_and_validation() -> None:
    a = ToolCall.from_mapping("researcher", "search", {"q": "x", "lang": "zh"})
    b = ToolCall.from_mapping("writer", "search", {"lang": "zh", "q": "x"})
    assert a.fingerprint == b.fingerprint  # 忽略 agent，参数排序稳定
    assert a.actor_action != b.actor_action
    with pytest.raises(ValueError):
        ToolCall(agent="", tool="search")
    with pytest.raises(ValueError):
        WriteOp(agent="r", key="", value="v")
    assert preview("a" * 60).endswith("…")


def test_exact_repeat_streak() -> None:
    first = ToolCall.from_mapping("r", "search", {"q": "same"})
    second = ToolCall.from_mapping("r", "search", {"q": "same"})
    assert (
        check_exact_repeat([], first, max_consecutive=2, step_index=0) is None
    )
    hit = check_exact_repeat([first], second, max_consecutive=2, step_index=1)
    assert hit is not None
    assert hit.kind == VIOLATION_EXACT_REPEAT
    assert hit.step_index == 1

    other = ToolCall.from_mapping("r", "search", {"q": "other"})
    assert (
        check_exact_repeat([first], other, max_consecutive=2, step_index=1) is None
    )


def test_frequency_in_window() -> None:
    hot = ToolCall.from_mapping("r", "search", {"q": "hot"})
    noise = ToolCall.from_mapping("r", "calc", {"expr": "1"})
    history = [hot, noise, hot, noise]
    # 窗口内已有 2 次 hot，本次再来 → 3
    hit = check_frequency(
        history,
        hot,
        window_size=6,
        max_same=3,
        step_index=4,
    )
    assert hit is not None
    assert hit.kind == VIOLATION_FREQUENCY

    assert (
        check_frequency(
            [hot, noise],
            hot,
            window_size=6,
            max_same=3,
            step_index=2,
        )
        is None
    )


def test_ping_pong_pattern() -> None:
    steps = [
        ToolCall.from_mapping("researcher", "search", {"q": "a"}),
        ToolCall.from_mapping("writer", "draft", {"section": "intro"}),
        ToolCall.from_mapping("researcher", "search", {"q": "b"}),
    ]
    fourth = ToolCall.from_mapping("writer", "draft", {"section": "intro"})
    hit = check_ping_pong(steps, fourth, min_turns=4, step_index=3)
    assert hit is not None
    assert hit.kind == VIOLATION_PING_PONG

    # 同角色连续 → 不是乒乓
    broken = ToolCall.from_mapping("researcher", "search", {"q": "c"})
    assert check_ping_pong(steps, broken, min_turns=4, step_index=3) is None


def test_write_conflict_rules() -> None:
    state = GuardState()
    assert (
        check_write_conflict(
            state, WriteOp("researcher", "draft", "v1"), step_index=0
        )
        is None
    )
    state.blackboard["draft"] = ("researcher", "v1")

    # 同 agent 覆盖
    assert (
        check_write_conflict(
            state, WriteOp("researcher", "draft", "v2"), step_index=1
        )
        is None
    )
    # 异 agent 同值（幂等）
    assert (
        check_write_conflict(
            state, WriteOp("writer", "draft", "v1"), step_index=1
        )
        is None
    )
    # 异 agent 异值
    hit = check_write_conflict(
        state, WriteOp("writer", "draft", "other"), step_index=1
    )
    assert hit is not None
    assert hit.kind == VIOLATION_WRITE_CONFLICT


def test_apply_does_not_mutate_on_violation() -> None:
    state = GuardState()
    config = GuardConfig()
    first = ToolCall.from_mapping("r", "search", {"q": "x"})
    assert apply_tool_call(state, first, config, step_index=0) is None
    assert len(state.tool_history) == 1

    dup = ToolCall.from_mapping("r", "search", {"q": "x"})
    hit = apply_tool_call(state, dup, config, step_index=1)
    assert hit is not None
    assert len(state.tool_history) == 1  # 未写入

    assert apply_write(state, WriteOp("r", "k", "1"), step_index=2) is None
    assert state.blackboard["k"] == ("r", "1")
    conflict = apply_write(state, WriteOp("w", "k", "2"), step_index=3)
    assert conflict is not None
    assert state.blackboard["k"] == ("r", "1")


def test_session_happy_path() -> None:
    steps = build_demo_cases()["happy"]
    result = run_guarded_session(steps)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_OK
    assert sm["steps_applied"] == len(steps)
    assert sm["violation_kind"] == ""
    assert sm["trace_actions"][0] == "start"
    assert sm["trace_actions"][-1] == "done"
    assert "findings" in sm["board_keys"]
    assert "article" in sm["board_keys"]


def test_session_exact_repeat_aborts() -> None:
    steps = build_demo_cases()["exact_repeat"]
    result = run_guarded_session(steps)
    sm = summarize_result(result)
    assert sm["status"] == STATUS_ABORTED
    assert sm["steps_applied"] == 1
    assert sm["violation_kind"] == VIOLATION_EXACT_REPEAT
    assert "guard_trip" in sm["trace_actions"]
    assert sm["trace_actions"][-1] == "abort"


def test_session_frequency_and_ping_pong() -> None:
    freq = run_guarded_session(build_demo_cases()["frequency"])
    assert freq.status == STATUS_ABORTED
    assert freq.violations[0].kind == VIOLATION_FREQUENCY
    assert freq.steps_applied == 4

    ping = run_guarded_session(build_demo_cases()["ping_pong"])
    assert ping.status == STATUS_ABORTED
    assert ping.violations[0].kind == VIOLATION_PING_PONG
    assert ping.steps_applied == 3


def test_session_write_conflict_and_config_disable_ping() -> None:
    conflict = run_guarded_session(build_demo_cases()["write_conflict"])
    assert conflict.status == STATUS_ABORTED
    assert conflict.violations[0].kind == VIOLATION_WRITE_CONFLICT
    assert conflict.steps_applied == 1
    assert conflict.final_blackboard["draft"][0] == "researcher"

    # 关闭乒乓后，同一序列应能跑完工具步（不含写冲突）
    ping_steps = build_demo_cases()["ping_pong"]
    disabled = run_guarded_session(
        ping_steps, config=GuardConfig(detect_ping_pong=False)
    )
    assert disabled.status == STATUS_OK
    assert disabled.steps_applied == len(ping_steps)


def test_demo_suite_and_report() -> None:
    cases = build_demo_cases()
    assert set(cases) == {
        "happy",
        "exact_repeat",
        "frequency",
        "ping_pong",
        "write_conflict",
    }
    results = run_demo_suite()
    assert results["happy"].status == STATUS_OK
    assert results["exact_repeat"].violations[0].kind == VIOLATION_EXACT_REPEAT
    assert results["frequency"].violations[0].kind == VIOLATION_FREQUENCY
    assert results["ping_pong"].violations[0].kind == VIOLATION_PING_PONG
    assert results["write_conflict"].violations[0].kind == VIOLATION_WRITE_CONFLICT

    report = render_loop_report(results)
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 78" in report
    assert DEFAULT_MAX_CONSECUTIVE >= 2
    assert DEFAULT_WINDOW_SIZE >= 2
    assert DEFAULT_MAX_SAME_IN_WINDOW >= 2
    assert DEFAULT_PING_PONG_MIN_TURNS >= 4

    trace_text = render_trace(results["happy"].trace)
    assert "tool_ok" in trace_text or "write_ok" in trace_text


def test_guard_config_validation() -> None:
    with pytest.raises(ValueError):
        GuardConfig(max_consecutive_identical=1)
    with pytest.raises(ValueError):
        GuardConfig(ping_pong_min_turns=3)
