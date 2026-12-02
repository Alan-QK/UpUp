"""Day 75 测试：周挑战 · 三角色协作。"""

from __future__ import annotations

import pytest

from research_crew import (
    KEY_DRAFT,
    KEY_FINDINGS,
    KEY_GOAL,
    KEY_REVIEW,
    MIN_DRAFT_LEN,
    MIN_GOAL_LEN,
    REQUIRED_REPORT_SECTIONS,
    ROLE_ORCHESTRATOR,
    ROLE_RESEARCHER,
    ROLE_REVIEWER,
    ROLE_WRITER,
    STATUS_APPROVED,
    STATUS_NEEDS_WORK,
    TOPIC_GOAL_POSTED,
    TOPIC_RESEARCH_DONE,
    TOPIC_REVIEW_DONE,
    TOPIC_REVISE_REQUESTED,
    TOPIC_WRITE_DONE,
    VERDICT_APPROVE,
    VERDICT_REVISE,
    AuditEntry,
    Blackboard,
    BusMessage,
    CrewResult,
    Finding,
    MessageBus,
    TraceEvent,
    build_demo_corpus,
    build_demo_goals,
    normalize_goal,
    preview_value,
    render_crew_report,
    render_trace,
    research_to_board,
    review_to_board,
    run_crew,
    search_corpus,
    summarize_crew,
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
    finding = Finding(source_id="vec-chroma", claim="x", confidence=0.5)
    assert "vec-chroma" in preview_value((finding,))


def test_blackboard_and_bus_basics() -> None:
    board = Blackboard()
    first = board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    assert first.action == "put"
    second = board.put(KEY_GOAL, "新目标", owner=ROLE_ORCHESTRATOR)
    assert second.action == "overwrite"
    assert board.get(KEY_GOAL) == "新目标"

    bus = MessageBus()
    seen: list[str] = []

    def on_goal(msg: BusMessage) -> None:
        seen.append(msg.topic)

    bus.subscribe(TOPIC_GOAL_POSTED, on_goal)
    bus.subscribe(TOPIC_GOAL_POSTED, on_goal)
    bus.publish(TOPIC_GOAL_POSTED, publisher=ROLE_ORCHESTRATOR, payload={"keys": [KEY_GOAL]})
    assert seen == [TOPIC_GOAL_POSTED]
    assert len(bus.history()) == 1


def test_search_and_research_to_board() -> None:
    corpus = build_demo_corpus()
    hits = search_corpus("对比向量数据库选型要点", corpus)
    assert len(hits) >= 1
    assert any(doc.doc_id.startswith("vec-") for doc in hits)

    board = Blackboard()
    bus = MessageBus()
    board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    findings = research_to_board(board, bus, corpus)
    assert len(findings) >= 1
    assert all(isinstance(f, Finding) for f in findings)
    assert board.get(KEY_FINDINGS) == findings
    assert bus.history()[-1].topic == TOPIC_RESEARCH_DONE


def test_write_review_happy_and_weak() -> None:
    board = Blackboard()
    bus = MessageBus()
    board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    findings = (
        Finding("vec-chroma", "Chroma 适合本地原型：本地验证", 0.7),
        Finding("vec-pgvector", "pgvector 适合生产：统一运维", 0.8),
    )
    board.put(KEY_FINDINGS, findings, owner=ROLE_RESEARCHER)

    weak = write_to_board(board, bus, weak=True)
    assert len(weak) < MIN_DRAFT_LEN
    assert "## 来源" not in weak
    review_weak = review_to_board(board, bus)
    assert review_weak["verdict"] == VERDICT_REVISE
    assert "draft_too_short" in review_weak["reasons"] or "missing_sources_section" in review_weak["reasons"]

    draft = write_to_board(board, bus, revision=True)
    assert "## 来源" in draft
    assert "修订稿" in draft
    assert "vec-chroma" in draft and "vec-pgvector" in draft
    assert len(draft) >= MIN_DRAFT_LEN
    review_ok = review_to_board(board, bus)
    assert review_ok["verdict"] == VERDICT_APPROVE
    assert review_ok["checked_by"] == ROLE_REVIEWER
    assert board.get(KEY_DRAFT) == draft
    assert board.get(KEY_REVIEW) == review_ok


def test_write_rejects_empty_findings() -> None:
    board = Blackboard()
    bus = MessageBus()
    board.put(KEY_GOAL, "对比向量数据库选型要点", owner=ROLE_ORCHESTRATOR)
    with pytest.raises(ValueError, match="empty findings"):
        write_to_board(board, bus)


def test_run_crew_happy_path() -> None:
    result = run_crew("对比向量数据库选型要点")
    assert isinstance(result, CrewResult)
    assert result.status == STATUS_APPROVED
    assert result.rounds == 1
    assert len(result.findings) >= 1
    assert "## 来源" in result.draft
    assert result.review["verdict"] == VERDICT_APPROVE
    actions = [e.action for e in result.trace]
    assert actions == ["post", "research", "write", "review", "done"]
    assert result.bus_topics[0] == TOPIC_GOAL_POSTED
    assert TOPIC_WRITE_DONE in result.bus_topics
    assert TOPIC_REVIEW_DONE in result.bus_topics
    owners = {entry.owner for entry in result.audit}
    assert ROLE_RESEARCHER in owners and ROLE_WRITER in owners and ROLE_REVIEWER in owners
    text = render_trace(result.trace)
    assert "[writer] write →" in text


def test_run_crew_revise_loop() -> None:
    result = run_crew(
        "对比向量数据库选型要点",
        force_first_revise=True,
        max_rounds=2,
    )
    assert result.status == STATUS_APPROVED
    assert result.rounds == 2
    actions = [e.action for e in result.trace]
    assert actions == [
        "post",
        "research",
        "write",
        "review",
        "request_revise",
        "revise",
        "review",
        "done",
    ]
    assert TOPIC_REVISE_REQUESTED in result.bus_topics
    assert "修订稿" in result.draft
    assert result.review["verdict"] == VERDICT_APPROVE


def test_run_crew_needs_work_when_max_rounds_one() -> None:
    result = run_crew(
        "对比向量数据库选型要点",
        force_first_revise=True,
        max_rounds=1,
    )
    assert result.status == STATUS_NEEDS_WORK
    assert result.rounds == 1
    assert result.review["verdict"] == VERDICT_REVISE
    actions = [e.action for e in result.trace]
    assert actions == ["post", "research", "write", "review", "done"]


def test_demo_goals_summarize_and_report() -> None:
    goals = build_demo_goals()
    assert len(goals) == 4
    assert goals[0] == "对比向量数据库选型要点"
    happy = [run_crew(g) for g in goals]
    assert all(r.status == STATUS_APPROVED for r in happy)
    sm = summarize_crew(happy[0])
    assert sm["findings_count"] == len(happy[0].findings)
    assert sm["trace_actions"] == ["post", "research", "write", "review", "done"]
    assert isinstance(sm["source_ids"], list)

    revise = run_crew(goals[0], force_first_revise=True, max_rounds=2)
    report = render_crew_report([*happy, revise])
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in report
    assert "Day 76" in report
    assert "approved=" in report


def test_validation_edges() -> None:
    with pytest.raises(ValueError):
        AuditEntry(key="", owner="a", action="put", value_preview="x")
    with pytest.raises(ValueError):
        BusMessage(topic="", publisher="a", payload={})
    with pytest.raises(ValueError):
        TraceEvent(role="", action="x", detail="")
    with pytest.raises(ValueError):
        CrewResult(
            goal="合法目标文本",
            findings=(),
            draft="d",
            review={"verdict": "approve"},
            status="approved",
            rounds=1,
            trace=(),
            audit=(),
            bus_topics=(),
        )
    with pytest.raises(ValueError):
        run_crew("对比向量数据库选型要点", max_rounds=0)
