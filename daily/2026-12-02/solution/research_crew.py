"""Day 75 参考实现：周挑战 · 三角色协作（研究 + 写作 + 审校）。

综合 Week 15：
- Day 72 语料检索与结构化交接
- Day 73 角色边界（谁只做什么）
- Day 74 黑板 + 总线通信

全程只用标准库——不调用 LLM。
"""

from __future__ import annotations

import re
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
KEY_ROUND = "round"

TOPIC_GOAL_POSTED = "goal.posted"
TOPIC_RESEARCH_DONE = "research.done"
TOPIC_WRITE_DONE = "write.done"
TOPIC_REVIEW_DONE = "review.done"
TOPIC_REVISE_REQUESTED = "revise.requested"

STATUS_APPROVED = "approved"
STATUS_NEEDS_WORK = "needs_work"
STATUS_REJECTED = "rejected"

VERDICT_APPROVE = "approve"
VERDICT_REVISE = "revise"
VERDICT_REJECT = "reject"

MIN_GOAL_LEN = 4
MIN_DRAFT_LEN = 80
MAX_FINDINGS = 4
DEFAULT_MIN_SCORE = 1
DEFAULT_MAX_ROUNDS = 2

REQUIRED_REPORT_SECTIONS = (
    "本周地图",
    "三角色拓扑",
    "审校打回闭环",
    "今日演示统计",
    "下周预告",
)

_TOKEN_SPLIT = re.compile(r"[^\w\u4e00-\u9fff]+", re.UNICODE)


@dataclass(frozen=True)
class CorpusDoc:
    """语料库文档。"""

    doc_id: str
    title: str
    text: str
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.doc_id, str) or not self.doc_id.strip():
            raise ValueError("doc_id must be non-empty str")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be non-empty str")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("text must be non-empty str")
        if not isinstance(self.tags, tuple):
            raise TypeError("tags must be tuple")


@dataclass(frozen=True)
class Finding:
    """一条调研发现。"""

    source_id: str
    claim: str
    confidence: float

    def __post_init__(self) -> None:
        if not isinstance(self.source_id, str) or not self.source_id.strip():
            raise ValueError("source_id must be non-empty str")
        if not isinstance(self.claim, str) or not self.claim.strip():
            raise ValueError("claim must be non-empty str")
        if not isinstance(self.confidence, (int, float)):
            raise TypeError("confidence must be number")
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError("confidence must be in [0, 1]")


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
class CrewResult:
    """三角色协作总结果。"""

    goal: str
    findings: tuple[Finding, ...]
    draft: str
    review: dict[str, Any]
    status: str
    rounds: int
    trace: tuple[TraceEvent, ...]
    audit: tuple[AuditEntry, ...]
    bus_topics: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.status not in {
            STATUS_APPROVED,
            STATUS_NEEDS_WORK,
            STATUS_REJECTED,
        }:
            raise ValueError(f"invalid status: {self.status}")
        if self.rounds < 1:
            raise ValueError("rounds must be >= 1")
        if not isinstance(self.trace, tuple) or not self.trace:
            raise ValueError("trace must be non-empty tuple")
        if not isinstance(self.audit, tuple):
            raise TypeError("audit must be tuple")
        if not isinstance(self.bus_topics, tuple):
            raise TypeError("bus_topics must be tuple")
        if not isinstance(self.findings, tuple):
            raise TypeError("findings must be tuple")


def normalize_goal(text: str) -> str:
    """去掉首尾空白、压缩中间空白。过短则抛 ValueError。"""
    if not isinstance(text, str):
        raise TypeError("goal must be str")
    cleaned = " ".join(text.split())
    if len(cleaned) < MIN_GOAL_LEN:
        raise ValueError(f"goal too short (min {MIN_GOAL_LEN})")
    return cleaned


def preview_value(value: Any, *, limit: int = 48) -> str:
    """任意值压成短预览（审计用）。"""
    if isinstance(value, str):
        text = value
    elif isinstance(value, tuple):
        parts: list[str] = []
        for item in value:
            if isinstance(item, Finding):
                parts.append(item.source_id)
            else:
                parts.append(str(item))
        text = " | ".join(parts)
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


def tokenize(text: str) -> tuple[str, ...]:
    """简易分词。"""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    lowered = text.lower()
    parts = [p for p in _TOKEN_SPLIT.split(lowered) if p]
    if not parts and lowered.strip():
        parts = [lowered.strip()]
    return tuple(parts)


def build_demo_corpus() -> tuple[CorpusDoc, ...]:
    """固定演示语料。"""
    return (
        CorpusDoc(
            doc_id="vec-chroma",
            title="Chroma 适合本地原型",
            text="Chroma 是嵌入友好的本地向量库，适合快速验证 embedding 检索闭环。",
            tags=("chroma", "embedding", "向量", "本地"),
        ),
        CorpusDoc(
            doc_id="vec-pgvector",
            title="pgvector 适合生产 PostgreSQL",
            text="pgvector 把向量检索放进 PostgreSQL，便于与业务表统一运维。",
            tags=("pgvector", "postgresql", "生产", "向量"),
        ),
        CorpusDoc(
            doc_id="agent-tool",
            title="Tool Calling 与 ReAct",
            text="Agent 通过 tool calling 执行动作；ReAct 用思考-行动-观察循环驱动多步任务。",
            tags=("tool", "react", "agent", "工具"),
        ),
        CorpusDoc(
            doc_id="multi-agent",
            title="多智能体需要合约与痕迹",
            text="多角色协作要有交接合约、共享状态与可回放 trace，否则难调试。",
            tags=("多智能体", "协作", "trace", "合约"),
        ),
        CorpusDoc(
            doc_id="rag-cite",
            title="RAG 需要引用与拒答",
            text="RAG 回答应附带来源；低相关时宁可拒答，降低幻觉。",
            tags=("rag", "引用", "幻觉"),
        ),
        CorpusDoc(
            doc_id="frontend-sse",
            title="前端消费 SSE 流式输出",
            text="用 fetch + ReadableStream 消费 SSE，可边到边渲染助手回复与工具状态。",
            tags=("sse", "流式", "前端"),
        ),
    )


def score_doc(topic_tokens: Sequence[str], doc: CorpusDoc) -> int:
    """正文/tags 正向命中 + tag 作为 topic 子串的反向命中。"""
    if not isinstance(doc, CorpusDoc):
        raise TypeError("doc must be CorpusDoc")
    haystack = f"{doc.title} {doc.text}".lower()
    tag_blob = " ".join(doc.tags).lower()
    topic_joined = "".join(t.lower() for t in topic_tokens)
    score = 0
    for token in topic_tokens:
        t = token.lower()
        if not t:
            continue
        if t in haystack:
            score += 1
        if t in tag_blob:
            score += 1
    for tag in doc.tags:
        tl = tag.lower().strip()
        if tl and tl in topic_joined:
            score += 2
    return score


def search_corpus(
    topic: str,
    corpus: Sequence[CorpusDoc],
    *,
    min_score: int = DEFAULT_MIN_SCORE,
    limit: int = MAX_FINDINGS,
) -> tuple[CorpusDoc, ...]:
    """按分数降序返回命中文档。"""
    topic_norm = normalize_goal(topic)
    tokens = tokenize(topic_norm)
    if not tokens:
        tokens = (topic_norm.lower(),)

    scored: list[tuple[int, CorpusDoc]] = []
    for doc in corpus:
        s = score_doc(tokens, doc)
        if s >= min_score:
            scored.append((s, doc))
    scored.sort(key=lambda x: (-x[0], x[1].doc_id))
    if limit < 1:
        raise ValueError("limit must be >= 1")
    return tuple(doc for _, doc in scored[:limit])


def _first_sentence_or_clip(text: str, max_len: int = 40) -> str:
    clipped = text.strip()
    for sep in ("。", "！", "？", ".", "!", "?"):
        if sep in clipped:
            clipped = clipped.split(sep, 1)[0].strip()
            break
    if len(clipped) > max_len:
        clipped = clipped[:max_len].rstrip() + "…"
    return clipped


def research_to_board(
    board: Blackboard,
    bus: MessageBus,
    corpus: Sequence[CorpusDoc],
) -> tuple[Finding, ...]:
    """研究员：检索语料 → 写 findings → publish research.done。"""
    goal = board.get(KEY_GOAL)
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("missing goal on blackboard")

    hits = search_corpus(goal, corpus)
    if not hits:
        raise ValueError(f"no corpus hit for goal: {goal}")

    findings: list[Finding] = []
    for doc in hits:
        claim = f"{doc.title}：{_first_sentence_or_clip(doc.text)}"
        confidence = min(1.0, 0.45 + 0.1 * score_doc(tokenize(goal), doc))
        findings.append(
            Finding(
                source_id=doc.doc_id,
                claim=claim,
                confidence=float(confidence),
            )
        )

    packed = tuple(findings)
    board.put(KEY_FINDINGS, packed, owner=ROLE_RESEARCHER)
    bus.publish(
        TOPIC_RESEARCH_DONE,
        publisher=ROLE_RESEARCHER,
        payload={"keys": [KEY_FINDINGS], "count": len(packed)},
    )
    return packed


def write_to_board(
    board: Blackboard,
    bus: MessageBus,
    *,
    weak: bool = False,
    revision: bool = False,
) -> str:
    """写作者：读 findings，写 draft。

    weak=True 时故意产出不合格初稿（用于演示审校打回）。
    revision=True 时产出带「修订稿」标记与来源节的合格稿。
    """
    goal = board.get(KEY_GOAL)
    findings = board.get(KEY_FINDINGS)
    if findings is None or findings == ():
        raise ValueError("empty findings")
    if not isinstance(findings, tuple):
        raise TypeError("findings must be tuple")
    if not isinstance(goal, str):
        raise ValueError("missing goal on blackboard")

    if weak and not revision:
        draft = f"草稿：{goal}\n待补充。"
    else:
        lines: list[str] = []
        if revision:
            lines.append(f"# 修订稿：{goal}")
        else:
            lines.append(f"# 简报：{goal}")
        lines.append("")
        lines.append("## 要点")
        for item in findings:
            if not isinstance(item, Finding):
                raise TypeError("findings must contain Finding")
            lines.append(f"- {item.claim}（置信度 {item.confidence:.2f}）")
        lines.append("")
        lines.append("## 来源")
        seen: list[str] = []
        for item in findings:
            if item.source_id not in seen:
                seen.append(item.source_id)
                lines.append(f"- `{item.source_id}`")
        draft = "\n".join(lines)

    board.put(KEY_DRAFT, draft, owner=ROLE_WRITER)
    bus.publish(
        TOPIC_WRITE_DONE,
        publisher=ROLE_WRITER,
        payload={"keys": [KEY_DRAFT], "len": len(draft), "revision": revision},
    )
    return draft


def review_to_board(board: Blackboard, bus: MessageBus) -> dict[str, Any]:
    """审校者：读 draft，写 review，不直接改稿。"""
    draft = board.get(KEY_DRAFT)
    findings = board.get(KEY_FINDINGS)
    if not isinstance(draft, str):
        raise ValueError("missing draft")

    reasons: list[str] = []
    if len(draft) < MIN_DRAFT_LEN:
        reasons.append("draft_too_short")
    if "## 来源" not in draft:
        reasons.append("missing_sources_section")
    if isinstance(findings, tuple) and findings:
        missing = [
            f.source_id
            for f in findings
            if isinstance(f, Finding) and f.source_id not in draft
        ]
        if missing:
            reasons.append("missing_source_ids")

    if reasons:
        verdict = VERDICT_REVISE
        notes = "需修订：" + ",".join(reasons)
    else:
        verdict = VERDICT_APPROVE
        notes = f"结构完整，已批准（len={len(draft)}）"

    review = {
        "verdict": verdict,
        "notes": notes,
        "checked_by": ROLE_REVIEWER,
        "reasons": tuple(reasons),
    }
    board.put(KEY_REVIEW, review, owner=ROLE_REVIEWER)
    bus.publish(
        TOPIC_REVIEW_DONE,
        publisher=ROLE_REVIEWER,
        payload={"keys": [KEY_REVIEW], "verdict": verdict},
    )
    return review


def run_crew(
    goal: str,
    *,
    corpus: Sequence[CorpusDoc] | None = None,
    force_first_revise: bool = False,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
) -> CrewResult:
    """编排：post → research → write → review → (revise 循环) → done。

    force_first_revise=True 时首轮故意弱稿，验证审校打回后改稿。
    """
    if max_rounds < 1:
        raise ValueError("max_rounds must be >= 1")

    cleaned = normalize_goal(goal)
    docs = tuple(corpus) if corpus is not None else build_demo_corpus()
    board = Blackboard()
    bus = MessageBus()
    events: list[TraceEvent] = []

    board.put(KEY_GOAL, cleaned, owner=ROLE_ORCHESTRATOR)
    board.put(KEY_ROUND, 1, owner=ROLE_ORCHESTRATOR)
    bus.publish(
        TOPIC_GOAL_POSTED,
        publisher=ROLE_ORCHESTRATOR,
        payload={"keys": [KEY_GOAL]},
    )
    events.append(
        TraceEvent(role=ROLE_ORCHESTRATOR, action="post", detail=f"goal={cleaned}")
    )

    findings = research_to_board(board, bus, docs)
    events.append(
        TraceEvent(
            role=ROLE_RESEARCHER,
            action="research",
            detail=f"findings={len(findings)}",
        )
    )

    draft = ""
    review: dict[str, Any] = {}
    status = STATUS_NEEDS_WORK
    rounds = 0

    for round_no in range(1, max_rounds + 1):
        rounds = round_no
        board.put(KEY_ROUND, round_no, owner=ROLE_ORCHESTRATOR)
        is_revision = round_no > 1
        weak = force_first_revise and round_no == 1 and not is_revision

        draft = write_to_board(
            board,
            bus,
            weak=weak,
            revision=is_revision,
        )
        events.append(
            TraceEvent(
                role=ROLE_WRITER,
                action="revise" if is_revision else "write",
                detail=f"draft_len={len(draft)} round={round_no}",
            )
        )

        review = review_to_board(board, bus)
        events.append(
            TraceEvent(
                role=ROLE_REVIEWER,
                action="review",
                detail=f"verdict={review['verdict']} round={round_no}",
            )
        )

        if review["verdict"] == VERDICT_APPROVE:
            status = STATUS_APPROVED
            break

        if review["verdict"] == VERDICT_REJECT:
            status = STATUS_REJECTED
            break

        # revise：若还有轮次，发 revise.requested 再继续
        if round_no < max_rounds:
            bus.publish(
                TOPIC_REVISE_REQUESTED,
                publisher=ROLE_REVIEWER,
                payload={"keys": [KEY_REVIEW], "round": round_no},
            )
            events.append(
                TraceEvent(
                    role=ROLE_REVIEWER,
                    action="request_revise",
                    detail=f"round={round_no}",
                )
            )
        else:
            status = STATUS_NEEDS_WORK

    events.append(
        TraceEvent(
            role=ROLE_ORCHESTRATOR,
            action="done",
            detail=status,
        )
    )

    bus_topics: list[str] = []
    for message in bus.history():
        if message.topic not in bus_topics:
            bus_topics.append(message.topic)

    return CrewResult(
        goal=cleaned,
        findings=findings,
        draft=draft,
        review=review,
        status=status,
        rounds=rounds,
        trace=tuple(events),
        audit=board.audit_log(),
        bus_topics=tuple(bus_topics),
    )


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 打成多行文本。"""
    return "\n".join(f"[{ev.role}] {ev.action} → {ev.detail}" for ev in trace)


def summarize_crew(result: CrewResult) -> dict[str, object]:
    """结构化摘要。"""
    if not isinstance(result, CrewResult):
        raise TypeError("result must be CrewResult")
    return {
        "goal": result.goal,
        "status": result.status,
        "rounds": result.rounds,
        "findings_count": len(result.findings),
        "source_ids": [f.source_id for f in result.findings],
        "draft_len": len(result.draft),
        "verdict": result.review.get("verdict"),
        "audit_count": len(result.audit),
        "bus_topics": list(result.bus_topics),
        "trace_actions": [ev.action for ev in result.trace],
    }


def build_demo_goals() -> tuple[str, ...]:
    """四条演示目标（覆盖语料主题）。"""
    return (
        "对比向量数据库选型要点",
        "整理 Agent 工具调用要点",
        "总结多智能体协作实践",
        "梳理 RAG 引用与拒答",
    )


def render_crew_report(results: Sequence[CrewResult] | None = None) -> str:
    """周挑战学习报告（含规定二级标题）。"""
    if results is None:
        items = [run_crew(goal) for goal in build_demo_goals()]
        items.append(
            run_crew(
                "对比向量数据库选型要点",
                force_first_revise=True,
                max_rounds=2,
            )
        )
    else:
        items = list(results)
    if not items:
        raise ValueError("results must be non-empty")

    approved_n = sum(1 for r in items if r.status == STATUS_APPROVED)
    revise_n = sum(
        1 for r in items if "request_revise" in [e.action for e in r.trace]
    )

    lines: list[str] = [
        "# Day 75 学习报告｜周挑战：三角色协作",
        "",
        "## 本周地图",
        "Day71 决策是否拆角色 → Day72 流水线交接 → Day73 主管路由 → Day74 黑板总线 → 今日综合。",
        "周挑战验收的是「拓扑可演示 + 痕迹可回放」，不是文案更华丽。",
        "",
        "## 三角色拓扑",
        "Researcher 检索语料写 findings；Writer 只读 findings 成稿；Reviewer 只写 verdict，不直接改 draft。",
        "通信走黑板（事实）+ 总线（信号）；角色禁止互相直接调用。",
        "",
        "## 审校打回闭环",
        "不合格稿 → revise → Writer 覆盖 draft → 再审校；受 max_rounds 约束，防止无限改稿。",
        "前端类比：审核驳回工单 → 作者改 PR → 再 review。",
        "",
        "## 今日演示统计",
        f"- 任务数：{len(items)}（approved={approved_n}, 含打回={revise_n}）",
        "",
    ]
    for result in items:
        sm = summarize_crew(result)
        lines.append(
            f"- {sm['goal']}: status={sm['status']} rounds={sm['rounds']} "
            f"verdict={sm['verdict']} actions={sm['trace_actions']}"
        )

    lines.extend(
        [
            "",
            "## 下周预告",
            "Day 76 起进入 Week 16：HITL 审批节点——发布前人工确认。",
            "",
        ]
    )

    report = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        heading = f"## {section}"
        if heading not in report:
            raise RuntimeError(f"missing report section: {section}")
    return report
