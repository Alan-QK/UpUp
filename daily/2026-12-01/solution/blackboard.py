"""Day 74 参考实现：共享黑板 / 消息总线。

全程只用标准库——不调用 LLM。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

# --- 角色 / 槽位 / 主题 ---

ROLE_ORCHESTRATOR = "orchestrator"
ROLE_RESEARCHER = "researcher"
ROLE_WRITER = "writer"
ROLE_REVIEWER = "reviewer"

KEY_GOAL = "goal"
KEY_FINDINGS = "findings"
KEY_DRAFT = "draft"
KEY_REVIEW = "review"

TOPIC_GOAL_POSTED = "goal.posted"
TOPIC_RESEARCH_DONE = "research.done"
TOPIC_WRITE_DONE = "write.done"
TOPIC_REVIEW_DONE = "review.done"

REQUIRED_REPORT_SECTIONS = (
    "何为黑板与总线",
    "与流水线/主管模式的差别",
    "协作剧本",
    "今日演示统计",
    "明日预告",
)

MIN_GOAL_LEN = 4


@dataclass(frozen=True)
class AuditEntry:
    """黑板写入审计。"""

    key: str
    owner: str
    action: str
    value_preview: str

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("key must be non-empty str")
        if not isinstance(self.owner, str) or not self.owner.strip():
            raise ValueError("owner must be non-empty str")
        if self.action not in {"put", "overwrite"}:
            raise ValueError(f"invalid action: {self.action}")
        if not isinstance(self.value_preview, str):
            raise TypeError("value_preview must be str")


@dataclass(frozen=True)
class BusMessage:
    """总线上的一条消息。"""

    topic: str
    publisher: str
    payload: dict[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.topic, str) or not self.topic.strip():
            raise ValueError("topic must be non-empty str")
        if not isinstance(self.publisher, str) or not self.publisher.strip():
            raise ValueError("publisher must be non-empty str")
        if not isinstance(self.payload, dict):
            raise TypeError("payload must be dict")


@dataclass(frozen=True)
class TraceEvent:
    """协作轨迹事件。"""

    role: str
    action: str
    detail: str

    def __post_init__(self) -> None:
        if not isinstance(self.role, str) or not self.role.strip():
            raise ValueError("role must be non-empty str")
        if not isinstance(self.action, str) or not self.action.strip():
            raise ValueError("action must be non-empty str")
        if not isinstance(self.detail, str):
            raise TypeError("detail must be str")


@dataclass(frozen=True)
class CollaborationResult:
    """一次三角色协作的总结果。"""

    goal: str
    findings: tuple[str, ...]
    draft: str
    review: dict[str, Any]
    status: str
    trace: tuple[TraceEvent, ...]
    audit: tuple[AuditEntry, ...]
    bus_topics: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.status not in {"ok", "rejected"}:
            raise ValueError(f"invalid status: {self.status}")
        if not isinstance(self.trace, tuple) or not self.trace:
            raise ValueError("trace must be non-empty tuple")
        if not isinstance(self.audit, tuple):
            raise TypeError("audit must be tuple")
        if not isinstance(self.bus_topics, tuple):
            raise TypeError("bus_topics must be tuple")


def normalize_goal(text: str) -> str:
    """去掉首尾空白、压缩中间空白。过短则抛 ValueError。"""
    if not isinstance(text, str):
        raise TypeError("goal must be str")
    cleaned = " ".join(text.split())
    if len(cleaned) < MIN_GOAL_LEN:
        raise ValueError(f"goal too short (min {MIN_GOAL_LEN})")
    return cleaned


def preview_value(value: Any, *, limit: int = 48) -> str:
    """把任意值压成短预览字符串（审计用）。"""
    if isinstance(value, str):
        text = value
    elif isinstance(value, tuple):
        text = " | ".join(str(item) for item in value)
    elif isinstance(value, dict):
        text = ",".join(f"{k}={value[k]}" for k in value)
    else:
        text = str(value)
    text = " ".join(text.split())
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


class Blackboard:
    """带归属与审计的共享 KV。"""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._audit: list[AuditEntry] = []

    def put(self, key: str, value: Any, *, owner: str) -> AuditEntry:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key must be non-empty str")
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("owner must be non-empty str")
        action = "overwrite" if key in self._data else "put"
        entry = AuditEntry(
            key=key,
            owner=owner.strip(),
            action=action,
            value_preview=preview_value(value),
        )
        self._data[key] = value
        self._audit.append(entry)
        return entry

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def keys(self) -> tuple[str, ...]:
        return tuple(self._data.keys())

    def snapshot(self) -> dict[str, Any]:
        return dict(self._data)

    def audit_log(self) -> tuple[AuditEntry, ...]:
        return tuple(self._audit)


Subscriber = Callable[[BusMessage], None]


class MessageBus:
    """最小 pub/sub 总线。"""

    def __init__(self) -> None:
        self._subs: dict[str, list[Subscriber]] = {}
        self._history: list[BusMessage] = []

    def subscribe(self, topic: str, handler: Subscriber) -> None:
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic must be non-empty str")
        if not callable(handler):
            raise TypeError("handler must be callable")
        bucket = self._subs.setdefault(topic, [])
        if handler not in bucket:
            bucket.append(handler)

    def publish(
        self,
        topic: str,
        *,
        publisher: str,
        payload: dict[str, Any] | None = None,
    ) -> BusMessage:
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic must be non-empty str")
        if not isinstance(publisher, str) or not publisher.strip():
            raise ValueError("publisher must be non-empty str")
        message = BusMessage(
            topic=topic,
            publisher=publisher.strip(),
            payload={} if payload is None else dict(payload),
        )
        self._history.append(message)
        for handler in list(self._subs.get(topic, [])):
            handler(message)
        return message

    def history(self) -> tuple[BusMessage, ...]:
        return tuple(self._history)

    def topics(self) -> tuple[str, ...]:
        seen: list[str] = []
        for message in self._history:
            if message.topic not in seen:
                seen.append(message.topic)
        for topic in self._subs:
            if topic not in seen:
                seen.append(topic)
        return tuple(seen)


def research_to_board(board: Blackboard, bus: MessageBus) -> tuple[str, ...]:
    """研究员：读 goal，写 findings，publish research.done。"""
    goal = board.get(KEY_GOAL)
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("missing goal on blackboard")
    findings = (
        f"背景：围绕「{goal}」收集公开要点",
        f"候选：列出与「{goal}」相关的 2–3 个对比维度",
    )
    board.put(KEY_FINDINGS, findings, owner=ROLE_RESEARCHER)
    bus.publish(
        TOPIC_RESEARCH_DONE,
        publisher=ROLE_RESEARCHER,
        payload={"keys": [KEY_FINDINGS]},
    )
    return findings


def write_to_board(board: Blackboard, bus: MessageBus) -> str:
    """写作者：读 findings，写 draft，publish write.done。"""
    goal = board.get(KEY_GOAL)
    findings = board.get(KEY_FINDINGS)
    if findings is None or findings == ():
        raise ValueError("empty findings")
    if not isinstance(findings, tuple):
        raise TypeError("findings must be tuple")
    if not isinstance(goal, str):
        raise ValueError("missing goal on blackboard")
    lines = [f"标题：{goal}", "要点："]
    for item in findings:
        lines.append(f"- {item}")
    draft = "\n".join(lines)
    board.put(KEY_DRAFT, draft, owner=ROLE_WRITER)
    bus.publish(
        TOPIC_WRITE_DONE,
        publisher=ROLE_WRITER,
        payload={"keys": [KEY_DRAFT]},
    )
    return draft


def review_to_board(board: Blackboard, bus: MessageBus) -> dict[str, Any]:
    """审校者：读 draft，写 review，publish review.done。"""
    draft = board.get(KEY_DRAFT)
    if not isinstance(draft, str):
        raise ValueError("missing draft")
    verdict = "approve" if len(draft) >= 40 else "revise"
    review = {
        "verdict": verdict,
        "notes": f"已对照黑板检查 draft（len={len(draft)}）",
        "checked_by": ROLE_REVIEWER,
    }
    board.put(KEY_REVIEW, review, owner=ROLE_REVIEWER)
    bus.publish(
        TOPIC_REVIEW_DONE,
        publisher=ROLE_REVIEWER,
        payload={"keys": [KEY_REVIEW]},
    )
    return review


def run_collaboration(goal: str) -> CollaborationResult:
    """编排：post goal → research → write → review → done。"""
    cleaned = normalize_goal(goal)
    board = Blackboard()
    bus = MessageBus()
    events: list[TraceEvent] = []

    board.put(KEY_GOAL, cleaned, owner=ROLE_ORCHESTRATOR)
    bus.publish(
        TOPIC_GOAL_POSTED,
        publisher=ROLE_ORCHESTRATOR,
        payload={"keys": [KEY_GOAL]},
    )
    events.append(
        TraceEvent(
            role=ROLE_ORCHESTRATOR,
            action="post",
            detail=f"goal={cleaned}",
        )
    )

    findings = research_to_board(board, bus)
    events.append(
        TraceEvent(
            role=ROLE_RESEARCHER,
            action="research",
            detail=f"findings={len(findings)}",
        )
    )

    draft = write_to_board(board, bus)
    events.append(
        TraceEvent(
            role=ROLE_WRITER,
            action="write",
            detail=f"draft_len={len(draft)}",
        )
    )

    review = review_to_board(board, bus)
    events.append(
        TraceEvent(
            role=ROLE_REVIEWER,
            action="review",
            detail=f"verdict={review['verdict']}",
        )
    )
    events.append(
        TraceEvent(
            role=ROLE_ORCHESTRATOR,
            action="done",
            detail="ok",
        )
    )

    bus_topics: list[str] = []
    for message in bus.history():
        if message.topic not in bus_topics:
            bus_topics.append(message.topic)

    return CollaborationResult(
        goal=cleaned,
        findings=findings,
        draft=draft,
        review=review,
        status="ok",
        trace=tuple(events),
        audit=board.audit_log(),
        bus_topics=tuple(bus_topics),
    )


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 打成多行文本。"""
    return "\n".join(f"[{ev.role}] {ev.action} → {ev.detail}" for ev in trace)


def summarize_collaboration(result: CollaborationResult) -> dict[str, object]:
    """结构化摘要。"""
    if not isinstance(result, CollaborationResult):
        raise TypeError("result must be CollaborationResult")
    return {
        "goal": result.goal,
        "status": result.status,
        "findings_count": len(result.findings),
        "draft_len": len(result.draft),
        "verdict": result.review.get("verdict"),
        "audit_count": len(result.audit),
        "bus_topics": list(result.bus_topics),
        "trace_actions": [ev.action for ev in result.trace],
    }


def build_demo_goals() -> tuple[str, ...]:
    """四条演示目标。"""
    return (
        "对比向量数据库选型要点",
        "整理 Agent 评测指标清单",
        "总结多智能体通信模式",
        "梳理 RAG 引用溯源实践",
    )


def render_blackboard_report(
    results: Sequence[CollaborationResult] | None = None,
) -> str:
    """学习报告（含规定二级标题）。"""
    if results is None:
        items = [run_collaboration(goal) for goal in build_demo_goals()]
    else:
        items = list(results)
    if not items:
        raise ValueError("results must be non-empty")

    ok_n = sum(1 for r in items if r.status == "ok")
    approve_n = sum(1 for r in items if r.review.get("verdict") == "approve")

    lines: list[str] = [
        "# Day 74 学习报告｜共享黑板 / 消息总线",
        "",
        "## 何为黑板与总线",
        "黑板存共享事实（带归属审计）；总线按 topic 发通知，发布者不必认识订阅者。",
        "大内容进黑板，事件只携带 key 信号。",
        "",
        "## 与流水线/主管模式的差别",
        "流水线是点对点 Brief；主管-工人是路由分流；黑板让多角色读写同一事实区。",
        "耦合更弱，但必须有归属与审计，否则就是全局变量灾难。",
        "",
        "## 协作剧本",
        "orchestrator 贴 goal → researcher 写 findings → writer 写 draft → reviewer 写 review。",
        "角色之间不直接调用，只依赖 board / bus。",
        "",
        "## 今日演示统计",
        f"- 任务数：{len(items)}（ok={ok_n}, approve={approve_n}）",
        "",
    ]
    for result in items:
        sm = summarize_collaboration(result)
        lines.append(
            f"- {sm['goal']}: verdict={sm['verdict']} "
            f"actions={sm['trace_actions']}"
        )

    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 75 将做周挑战：三角色协作综合（研究 + 写作 + 审校）。",
            "",
        ]
    )

    report = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        heading = f"## {section}"
        if heading not in report:
            raise RuntimeError(f"missing report section: {section}")
    return report
