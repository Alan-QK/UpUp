"""Day 79 测试：演示脚本与样例任务。"""

from __future__ import annotations

import pytest

from demo_script import (
    FEATURE_BUDGET,
    FEATURE_CREW,
    FEATURE_HITL,
    FEATURE_LOOP,
    GUARDED_ACTIONS,
    HAPPY_ACTIONS,
    KIND_GUARDED,
    KIND_HAPPY,
    REQUIRED_REPORT_SECTIONS,
    STATUS_ABORTED_GUARD,
    STATUS_COMPLETED,
    TARGET_TOTAL_MAX_SEC,
    TARGET_TOTAL_MIN_SEC,
    TASK_GUARDED_ID,
    TASK_HAPPY_ID,
    DemoBeat,
    SampleTask,
    build_sample_tasks,
    estimate_duration,
    features_from_beats,
    get_sample_task,
    plan_beats,
    render_cue_card,
    render_demo_script,
    render_learning_report,
    render_trace,
    run_demo_suite,
    run_sample_task,
    summarize_result,
    total_demo_duration,
)


def test_sample_task_validation() -> None:
    with pytest.raises(ValueError):
        SampleTask("", "标题够长", KIND_HAPPY, "hook", "goal 够长了吗")
    with pytest.raises(ValueError):
        SampleTask("id", "短", KIND_HAPPY, "hook", "goal 够长了吗")
    with pytest.raises(ValueError):
        SampleTask("id", "标题够长", "weird", "hook", "goal 够长了吗")
    with pytest.raises(ValueError):
        SampleTask("id", "标题够长", KIND_HAPPY, "", "goal 够长了吗")
    with pytest.raises(ValueError):
        DemoBeat("", "line", 1, FEATURE_CREW)
    with pytest.raises(ValueError):
        DemoBeat("intro", "line", 0, FEATURE_CREW)
    with pytest.raises(ValueError):
        DemoBeat("intro", "line", 1, "nope")


def test_build_sample_tasks_fixed_pair() -> None:
    happy, guarded = build_sample_tasks()
    assert happy.task_id == TASK_HAPPY_ID
    assert happy.kind == KIND_HAPPY
    assert guarded.task_id == TASK_GUARDED_ID
    assert guarded.kind == KIND_GUARDED
    assert get_sample_task(TASK_HAPPY_ID).title == happy.title
    with pytest.raises(KeyError):
        get_sample_task("missing")


def test_plan_beats_happy_and_guarded() -> None:
    happy, guarded = build_sample_tasks()
    h_beats = plan_beats(happy)
    g_beats = plan_beats(guarded)
    assert tuple(b.action for b in h_beats) == HAPPY_ACTIONS
    assert tuple(b.action for b in g_beats) == GUARDED_ACTIONS
    assert estimate_duration(h_beats) == sum(b.seconds for b in h_beats)
    feats_h = features_from_beats(h_beats)
    feats_g = features_from_beats(g_beats)
    assert FEATURE_CREW in feats_h and FEATURE_HITL in feats_h and FEATURE_BUDGET in feats_h
    assert FEATURE_LOOP in feats_g and FEATURE_BUDGET in feats_g


def test_run_happy_completed() -> None:
    result = run_sample_task(TASK_HAPPY_ID)
    assert result.status == STATUS_COMPLETED
    assert result.task_id == TASK_HAPPY_ID
    assert set(result.features_shown) >= {FEATURE_CREW, FEATURE_HITL, FEATURE_BUDGET}
    assert tuple(b.action for b in result.beats) == HAPPY_ACTIONS
    sm = summarize_result(result)
    assert sm["status"] == STATUS_COMPLETED
    assert sm["beat_count"] == len(HAPPY_ACTIONS)


def test_run_guarded_aborted() -> None:
    result = run_sample_task(TASK_GUARDED_ID)
    assert result.status == STATUS_ABORTED_GUARD
    assert FEATURE_LOOP in result.features_shown
    assert FEATURE_BUDGET in result.features_shown
    assert tuple(b.action for b in result.beats) == GUARDED_ACTIONS
    assert "loop_trip" in render_trace(result)


def test_demo_suite_duration_window() -> None:
    results = run_demo_suite()
    assert set(results) == {TASK_HAPPY_ID, TASK_GUARDED_ID}
    total = total_demo_duration(results)
    assert TARGET_TOTAL_MIN_SEC <= total <= TARGET_TOTAL_MAX_SEC
    assert total == results[TASK_HAPPY_ID].duration_sec + results[TASK_GUARDED_ID].duration_sec


def test_cue_card_and_script() -> None:
    results = run_demo_suite()
    card = render_cue_card(results[TASK_HAPPY_ID])
    assert TASK_HAPPY_ID in card
    assert "hitl_approve" in card
    assert "口播拍点" in card
    script = render_demo_script(results)
    assert "三分钟" in script or "秒" in script
    assert TASK_GUARDED_ID in script or "重复" in script
    assert "护栏" in script or "loop" in script.lower()


def test_learning_report_sections_and_day80() -> None:
    report = render_learning_report(run_demo_suite())
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 80" in report
    assert TASK_HAPPY_ID in report and TASK_GUARDED_ID in report
