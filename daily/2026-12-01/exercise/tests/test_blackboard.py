"""Day 74 测试：共享黑板 / 消息总线。"""

from __future__ import annotations

import pytest

from blackboard import (
    KEY_DRAFT,
    KEY_FINDINGS,
    KEY_GOAL,
    KEY_REVIEW,
    MIN_GOAL_LEN,
    REQUIRED_REPORT_SECTIONS,
    ROLE_ORCHESTRATOR,
    ROLE_RESEARCHER,
    ROLE_REVIEWER,
    ROLE_WRITER,
    TOPIC_GOAL_POSTED,
    TOPIC_RESEARCH_DONE,
    TOPIC_REVIEW_DONE,
    TOPIC_WRITE_DONE,
    AuditEntry,
    Blackboard,
    BusMessage,
    CollaborationResult,
    MessageBus,
    TraceEvent,
    build_demo_goals,
    normalize_goal,
    preview_value,
    render_blackboard_report,
    render_trace,
    research_to_board,
    review_to_board,
    run_collaboration,
    summarize_collaboration,
    write_to_board,
)


def test_normalize_and_preview() -> None:
    assert normalize_goal("  对比   向量库  ") == "对比 向量库"
    with pytest.raises(TypeError):
        normalize_goal(123)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        normalize_goal("ab")
    assert len("x" * (MIN_GOAL_LEN - 1)) < MIN_GOAL_LEN
    assert preview_value("a" * 60).endswith("…")
    assert "x" in preview_value(("x", "y"))


def test_blackboard_put_get_audit() -> None:
    board = Blackboard()
    first = board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    assert first.action == "put"
    assert board.get(KEY_GOAL) == "对比向量数据库选型要点"
    second = board.put(KEY_GOAL, "新目标", owner=ROLE_ORCHESTRATOR)
    assert second.action == "overwrite"
    assert board.keys() == (KEY_GOAL,)
    audit = board.audit_log()
    assert len(audit) == 2
    assert audit[0].owner == ROLE_ORCHESTRATOR
    with pytest.raises(ValueError):
        board.put("", "x", owner="a")
    with pytest.raises(ValueError):
        board.put("k", "x", owner="")


def test_message_bus_pubsub_and_history() -> None:
    bus = MessageBus()
    seen: list[str] = []

    def on_goal(msg: BusMessage) -> None:
        seen.append(msg.topic)

    bus.subscribe(TOPIC_GOAL_POSTED, on_goal)
    bus.subscribe(TOPIC_GOAL_POSTED, on_goal)  # 去重
    message = bus.publish(
        TOPIC_GOAL_POSTED,
        publisher=ROLE_ORCHESTRATOR,
        payload={"keys": [KEY_GOAL]},
    )
    assert message.topic == TOPIC_GOAL_POSTED
    assert seen == [TOPIC_GOAL_POSTED]
    assert len(bus.history()) == 1
    assert TOPIC_GOAL_POSTED in bus.topics()

    bus.publish(TOPIC_RESEARCH_DONE, publisher=ROLE_RESEARCHER)
    assert [m.topic for m in bus.history()] == [
        TOPIC_GOAL_POSTED,
        TOPIC_RESEARCH_DONE,
    ]


def test_agents_read_board_not_each_other() -> None:
    board = Blackboard()
    bus = MessageBus()
    board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)

    findings = research_to_board(board, bus)
    assert len(findings) >= 2
    assert board.get(KEY_FINDINGS) == findings
    assert bus.history()[-1].topic == TOPIC_RESEARCH_DONE
    assert bus.history()[-1].payload["keys"] == [KEY_FINDINGS]

    draft = write_to_board(board, bus)
    assert "标题：" in draft
    assert "要点：" in draft
    assert board.get(KEY_DRAFT) == draft
    assert bus.history()[-1].topic == TOPIC_WRITE_DONE

    review = review_to_board(board, bus)
    assert review["checked_by"] == ROLE_REVIEWER
    assert review["verdict"] in {"approve", "revise"}
    assert "draft" in review["notes"] or "黑板" in review["notes"]
    assert board.get(KEY_REVIEW) == review
    assert bus.history()[-1].topic == TOPIC_REVIEW_DONE


def test_write_rejects_empty_findings() -> None:
    board = Blackboard()
    bus = MessageBus()
    board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    with pytest.raises(ValueError, match="empty findings"):
        write_to_board(board, bus)


def test_review_rejects_missing_draft() -> None:
    board = Blackboard()
    bus = MessageBus()
    with pytest.raises(ValueError, match="missing draft"):
        review_to_board(board, bus)


def test_run_collaboration_trace_order() -> None:
    result = run_collaboration("对比向量数据库选型要点")
    assert isinstance(result, CollaborationResult)
    assert result.status == "ok"
    assert len(result.findings) >= 2
    assert result.draft
    assert result.review["verdict"] in {"approve", "revise"}
    actions = [e.action for e in result.trace]
    roles = [e.role for e in result.trace]
    assert actions == ["post", "research", "write", "review", "done"]
    assert roles == [
        ROLE_ORCHESTRATOR,
        ROLE_RESEARCHER,
        ROLE_WRITER,
        ROLE_REVIEWER,
        ROLE_ORCHESTRATOR,
    ]
    assert result.bus_topics == (
        TOPIC_GOAL_POSTED,
        TOPIC_RESEARCH_DONE,
        TOPIC_WRITE_DONE,
        TOPIC_REVIEW_DONE,
    )
    owners = {entry.owner for entry in result.audit}
    assert ROLE_RESEARCHER in owners and ROLE_WRITER in owners
    text = render_trace(result.trace)
    assert "[writer] write →" in text


def test_demo_goals_and_summarize() -> None:
    goals = build_demo_goals()
    assert len(goals) == 4
    assert goals[0] == "对比向量数据库选型要点"
    results = [run_collaboration(g) for g in goals]
    assert all(r.status == "ok" for r in results)
    sm = summarize_collaboration(results[0])
    assert sm["findings_count"] == 2
    assert sm["trace_actions"] == ["post", "research", "write", "review", "done"]
    assert sm["bus_topics"][0] == TOPIC_GOAL_POSTED


def test_report_sections() -> None:
    results = [run_collaboration(g) for g in build_demo_goals()]
    report = render_blackboard_report(results)
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 75" in report
    assert "ok=" in report


def test_validation_edges() -> None:
    with pytest.raises(ValueError):
        AuditEntry(key="", owner="a", action="put", value_preview="x")
    with pytest.raises(ValueError):
        AuditEntry(key="k", owner="a", action="delete", value_preview="x")
    with pytest.raises(ValueError):
        BusMessage(topic="", publisher="a", payload={})
    with pytest.raises(ValueError):
        TraceEvent(role="", action="x", detail="")
    with pytest.raises(ValueError):
        CollaborationResult(
            goal="合法目标文本",
            findings=("a", "b"),
            draft="d",
            review={"verdict": "approve"},
            status="ok",
            trace=(),
            audit=(),
            bus_topics=(),
        )
