"""Day 73 测试：主管-工人模式。"""

from __future__ import annotations

import pytest

from supervisor import (
    KIND_CODE,
    KIND_ESCALATE,
    KIND_OPS,
    KIND_REJECT,
    KIND_RESEARCH,
    KIND_WRITE,
    MIN_TASK_LEN,
    REQUIRED_REPORT_SECTIONS,
    Classification,
    DispatchResult,
    Task,
    TraceEvent,
    WorkResult,
    build_demo_tasks,
    build_worker_registry,
    classify_task,
    dispatch,
    normalize_task,
    render_supervisor_report,
    render_trace,
    score_kinds,
    summarize_dispatch,
)


def test_normalize_task() -> None:
    assert normalize_task("  调研   资料  ") == "调研 资料"
    with pytest.raises(TypeError):
        normalize_task(123)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_task(" ")
    with pytest.raises(ValueError):
        normalize_task("ab")
    assert len("x" * (MIN_TASK_LEN - 1)) < MIN_TASK_LEN


def test_score_and_classify_happy_paths() -> None:
    assert classify_task("调研向量数据库选型资料").kind == KIND_RESEARCH
    assert classify_task("撰写一篇 Agent 入门博客大纲").kind == KIND_WRITE
    assert classify_task("修复登录接口的 bug 并补单元测试").kind == KIND_CODE
    assert classify_task("生产环境告警后准备回滚发布").kind == KIND_OPS

    scores = score_kinds("调研向量数据库选型资料")
    assert set(scores) == {KIND_RESEARCH, KIND_WRITE, KIND_CODE, KIND_OPS}
    assert scores[KIND_RESEARCH] >= 1


def test_classify_reject_and_escalate() -> None:
    rejected = classify_task("今天天气怎么样")
    assert rejected.kind == KIND_REJECT
    assert "no signal" in rejected.reason

    escalated = classify_task("调研后撰写并部署上线一整套")
    assert escalated.kind == KIND_ESCALATE
    assert "tie" in escalated.reason


def test_workers_via_registry() -> None:
    registry = build_worker_registry()
    assert set(registry) == {KIND_RESEARCH, KIND_WRITE, KIND_CODE, KIND_OPS}
    task = Task(text="调研向量数据库选型资料", task_id="x")
    research = registry[KIND_RESEARCH](task)
    assert research.worker == KIND_RESEARCH
    assert "调研" in research.summary
    assert len(research.artifacts) >= 2

    write = registry[KIND_WRITE](Task(text="撰写一篇博客大纲"))
    assert "草稿" in write.summary
    code = registry[KIND_CODE](Task(text="修复 bug 并补单元测试"))
    assert "实现" in code.summary
    ops = registry[KIND_OPS](Task(text="告警后回滚发布"))
    assert "运维" in ops.summary


def test_dispatch_ok_trace_order() -> None:
    result = dispatch("调研向量数据库选型资料", task_id="ok1")
    assert isinstance(result, DispatchResult)
    assert result.status == "ok"
    assert result.work is not None
    assert result.work.worker == KIND_RESEARCH
    actions = [e.action for e in result.trace]
    roles = [e.role for e in result.trace]
    assert actions == ["classify", "assign", "work", "done"]
    assert roles[0] == "supervisor"
    assert roles[2] == KIND_RESEARCH
    text = render_trace(result.trace)
    assert "[supervisor] assign →" in text
    assert f"[{KIND_RESEARCH}] work →" in text


def test_dispatch_reject_and_escalate_traces() -> None:
    rejected = dispatch(Task(text="今天天气怎么样", task_id="r1"))
    assert rejected.status == "rejected"
    assert rejected.work is None
    assert [e.action for e in rejected.trace] == ["classify", "reject"]

    escalated = dispatch("调研后撰写并部署上线一整套")
    assert escalated.status == "escalated"
    assert escalated.work is None
    assert [e.action for e in escalated.trace] == ["classify", "escalate"]
    assert "needs_human" in escalated.trace[-1].detail


def test_demo_tasks_and_summarize() -> None:
    tasks = build_demo_tasks()
    assert len(tasks) == 6
    expected = [
        KIND_RESEARCH,
        KIND_WRITE,
        KIND_CODE,
        KIND_OPS,
        KIND_REJECT,
        KIND_ESCALATE,
    ]
    results = [dispatch(t) for t in tasks]
    assert [r.classification.kind for r in results] == expected

    sm = summarize_dispatch(results[0])
    assert sm["status"] == "ok"
    assert sm["kind"] == KIND_RESEARCH
    assert sm["artifact_count"] == 2
    assert sm["trace_actions"] == ["classify", "assign", "work", "done"]


def test_report_sections() -> None:
    results = [dispatch(t) for t in build_demo_tasks()]
    report = render_supervisor_report(results)
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 74" in report
    assert "ok=" in report


def test_validation_edges() -> None:
    with pytest.raises(ValueError):
        Task(text="合法任务", task_id="")
    with pytest.raises(ValueError):
        Classification(kind="boss", scores={}, reason="x")
    with pytest.raises(ValueError):
        WorkResult(worker="boss", summary="x", artifacts=())
    with pytest.raises(ValueError):
        TraceEvent(role="", action="x", detail="")
    with pytest.raises(ValueError):
        DispatchResult(
            task=Task(text="合法任务文本"),
            classification=Classification(
                kind=KIND_REJECT,
                scores={k: 0 for k in (KIND_RESEARCH, KIND_WRITE, KIND_CODE, KIND_OPS)},
                reason="no signal matched any worker",
            ),
            status="ok",
            work=None,
            trace=(TraceEvent(role="supervisor", action="classify", detail="x"),),
        )
