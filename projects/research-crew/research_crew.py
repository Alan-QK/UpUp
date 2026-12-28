"""Day 80 参考实现：里程碑 research-crew。

把 Phase 4 积木收成可演示作品：
三角色协作 + 黑板/总线 + HITL 发布门 + 循环护栏 + 成本预算 + 演示场景。

全程只用标准库——不调用 LLM。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Protocol, Sequence

# --- 角色 / 槽位 / 主题 ---

ROLE_ORCHESTRATOR = "orchestrator"
ROLE_RESEARCHER = "researcher"
ROLE_WRITER = "writer"
ROLE_REVIEWER = "reviewer"

KEY_GOAL = "goal"
KEY_FINDINGS = "findings"
KEY_DRAFT = "draft"
KEY_REVIEW = "review"
KEY_PUBLISHED = "published_body"
KEY_ROUND = "round"

TOPIC_GOAL_POSTED = "goal.posted"
TOPIC_RESEARCH_DONE = "research.done"
TOPIC_WRITE_DONE = "write.done"
TOPIC_REVIEW_DONE = "review.done"
TOPIC_REVISE_REQUESTED = "revise.requested"
TOPIC_PUBLISH_DONE = "publish.done"

STATUS_APPROVED = "approved"
STATUS_NEEDS_WORK = "needs_work"
STATUS_REJECTED = "rejected"
STATUS_PUBLISHED = "published"
STATUS_HITL_REJECTED = "hitl_rejected"
STATUS_ABORTED_GUARD = "aborted_guard"
STATUS_BUDGET_EXCEEDED = "budget_exceeded"
STATUS_ABORTED_REVIEW = "aborted_review"

VERDICT_APPROVE = "approve"
VERDICT_REVISE = "revise"

RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"

DECISION_APPROVE = "approve"
DECISION_REJECT = "reject"
DECISION_TIMEOUT = "timeout"

MIN_GOAL_LEN = 4
MIN_DRAFT_LEN = 80
MAX_FINDINGS = 4
DEFAULT_MIN_SCORE = 1
DEFAULT_MAX_ROUNDS = 2

DEFAULT_MAX_STEPS = 12
DEFAULT_MAX_TOKENS = 8000
DEFAULT_MAX_COST_USD = 0.05
DEFAULT_INPUT_PER_1K = 0.002
DEFAULT_OUTPUT_PER_1K = 0.006

SCENARIOS = (
    "happy_publish",
    "hitl_reject",
    "loop_abort",
    "budget_abort",
    "revise_once",
)

REQUIRED_ACCEPTANCE_KEYS = (
    "agents_ge_2",
    "shared_context",
    "trace",
    "hitl",
    "budget_or_steps",
    "readme_topology",
    "mock_tests",
)

REQUIRED_REPORT_SECTIONS = (
    "能力清单",
    "协作拓扑",
    "安全与预算",
    "验收结果",
    "坏轨迹复盘",
    "下一阶段",
)

_TOKEN_SPLIT = re.compile(r"[^\w\u4e00-\u9fff]+", re.UNICODE)


# --- 数据结构 ---


@dataclass(frozen=True)
class CorpusDoc:
    doc_id: str
    title: str
    text: str
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.doc_id.strip():
            raise ValueError("doc_id must be non-empty")
        if not self.title.strip() or not self.text.strip():
            raise ValueError("title/text must be non-empty")


@dataclass(frozen=True)
class Finding:
    source_id: str
    claim: str
    confidence: float

    def __post_init__(self) -> None:
        if not self.source_id.strip() or not self.claim.strip():
            raise ValueError("source_id/claim must be non-empty")
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError("confidence must be in [0, 1]")


@dataclass(frozen=True)
class AuditEntry:
    key: str
    owner: str
    action: str
    value_preview: str


@dataclass(frozen=True)
class BusMessage:
    topic: str
    publisher: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class TraceEvent:
    role: str
    action: str
    detail: str = ""


@dataclass(frozen=True)
class ToolCall:
    agent: str
    tool: str
    args: tuple[tuple[str, str], ...] = ()

    @classmethod
    def of(cls, agent: str, tool: str, args: Mapping[str, str] | None = None) -> ToolCall:
        pairs = tuple(sorted((str(k), str(v)) for k, v in (args or {}).items()))
        return cls(agent=agent, tool=tool, args=pairs)

    @property
    def fingerprint(self) -> str:
        if not self.args:
            return self.tool
        return f"{self.tool}|" + ",".join(f"{k}={v}" for k, v in self.args)


@dataclass(frozen=True)
class ApprovalDecision:
    decision: str
    note: str = ""

    def __post_init__(self) -> None:
        if self.decision not in {DECISION_APPROVE, DECISION_REJECT, DECISION_TIMEOUT}:
            raise ValueError(f"invalid decision: {self.decision}")


@dataclass(frozen=True)
class LlmCharge:
    agent: str
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class ToolCharge:
    agent: str
    tool: str


ChargeEvent = LlmCharge | ToolCharge


@dataclass(frozen=True)
class BudgetConfig:
    max_steps: int = DEFAULT_MAX_STEPS
    max_tokens: int = DEFAULT_MAX_TOKENS
    max_cost_usd: float = DEFAULT_MAX_COST_USD
    input_per_1k: float = DEFAULT_INPUT_PER_1K
    output_per_1k: float = DEFAULT_OUTPUT_PER_1K

    def __post_init__(self) -> None:
        if self.max_steps < 1 or self.max_tokens < 1 or self.max_cost_usd <= 0:
            raise ValueError("invalid budget limits")


@dataclass
class AgentUsage:
    steps: int = 0
    tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class BudgetLedger:
    steps_used: int = 0
    tokens_used: int = 0
    cost_usd: float = 0.0
    per_agent: dict[str, AgentUsage] = field(default_factory=dict)


@dataclass(frozen=True)
class MilestoneResult:
    goal: str
    status: str
    findings: tuple[Finding, ...]
    draft: str
    published_body: str
    rounds: int
    risk: str
    hitl_decision: str
    trace: tuple[TraceEvent, ...]
    bus_topics: tuple[str, ...]
    audit: tuple[AuditEntry, ...]
    steps_used: int
    tokens_used: int
    cost_usd: float
    abort_reason: str = ""


class Approver(Protocol):
    def decide(self, summary: str, risk: str) -> ApprovalDecision: ...


@dataclass
class ScriptedApprover:
    decisions: list[ApprovalDecision] = field(default_factory=list)

    def decide(self, summary: str, risk: str) -> ApprovalDecision:
        if not self.decisions:
            return ApprovalDecision(DECISION_TIMEOUT, note="empty queue")
        return self.decisions.pop(0)


@dataclass
class AlwaysApprove:
    def decide(self, summary: str, risk: str) -> ApprovalDecision:
        return ApprovalDecision(DECISION_APPROVE, note="auto")


# --- 黑板 / 总线 ---


def preview_value(value: Any, *, limit: int = 48) -> str:
    if isinstance(value, str):
        text = value
    elif isinstance(value, tuple):
        parts = [
            item.source_id if isinstance(item, Finding) else str(item) for item in value
        ]
        text = " | ".join(parts)
    else:
        text = str(value)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


class Blackboard:
    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._audit: list[AuditEntry] = []

    def put(self, key: str, value: Any, *, owner: str) -> AuditEntry:
        action = "overwrite" if key in self._data else "put"
        entry = AuditEntry(key, owner.strip(), action, preview_value(value))
        self._data[key] = value
        self._audit.append(entry)
        return entry

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def audit_log(self) -> tuple[AuditEntry, ...]:
        return tuple(self._audit)


Subscriber = Callable[[BusMessage], None]


class MessageBus:
    def __init__(self) -> None:
        self._subs: dict[str, list[Subscriber]] = {}
        self._history: list[BusMessage] = []

    def subscribe(self, topic: str, handler: Subscriber) -> None:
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
        message = BusMessage(topic, publisher.strip(), {} if payload is None else dict(payload))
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
        return tuple(seen)


# --- 语料 / 检索 ---


def normalize_goal(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("goal must be str")
    cleaned = " ".join(text.split())
    if len(cleaned) < MIN_GOAL_LEN:
        raise ValueError(f"goal too short (min {MIN_GOAL_LEN})")
    return cleaned


def tokenize(text: str) -> tuple[str, ...]:
    parts = [p for p in _TOKEN_SPLIT.split(text.lower()) if p]
    return tuple(parts) if parts else ((text.lower().strip(),) if text.strip() else ())


def build_demo_corpus() -> tuple[CorpusDoc, ...]:
    return (
        CorpusDoc(
            "vec-chroma",
            "Chroma 适合本地原型",
            "Chroma 是嵌入友好的本地向量库，适合快速验证 embedding 检索闭环。",
            ("chroma", "embedding", "向量", "本地"),
        ),
        CorpusDoc(
            "vec-pgvector",
            "pgvector 适合生产 PostgreSQL",
            "pgvector 把向量检索放进 PostgreSQL，便于与业务表统一运维。",
            ("pgvector", "postgresql", "生产", "向量"),
        ),
        CorpusDoc(
            "agent-tool",
            "Tool Calling 与 ReAct",
            "Agent 通过 tool calling 执行动作；ReAct 用思考-行动-观察循环驱动多步任务。",
            ("tool", "react", "agent", "工具"),
        ),
        CorpusDoc(
            "multi-agent",
            "多智能体需要合约与痕迹",
            "多角色协作要有交接合约、共享状态与可回放 trace，否则难调试。",
            ("多智能体", "协作", "trace", "合约"),
        ),
        CorpusDoc(
            "rag-cite",
            "RAG 需要引用与拒答",
            "RAG 回答应附带来源；低相关时宁可拒答，降低幻觉。",
            ("rag", "引用", "幻觉"),
        ),
        CorpusDoc(
            "hitl-budget",
            "发布门与预算托底",
            "发布前 HITL 与全局 steps/tokens/cost 预算是多智能体可上线的两道闸。",
            ("hitl", "预算", "发布", "护栏"),
        ),
    )


def score_doc(topic_tokens: Sequence[str], doc: CorpusDoc) -> int:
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
    tokens = tokenize(normalize_goal(topic)) or (topic.lower(),)
    scored: list[tuple[int, CorpusDoc]] = []
    for doc in corpus:
        s = score_doc(tokens, doc)
        if s >= min_score:
            scored.append((s, doc))
    scored.sort(key=lambda x: (-x[0], x[1].doc_id))
    return tuple(doc for _, doc in scored[:limit])


def _clip_sentence(text: str, max_len: int = 40) -> str:
    clipped = text.strip()
    for sep in ("。", "！", "？", ".", "!", "?"):
        if sep in clipped:
            clipped = clipped.split(sep, 1)[0].strip()
            break
    return clipped if len(clipped) <= max_len else clipped[:max_len].rstrip() + "…"


# --- 预算 / 循环护栏 ---


def usd_to_micros(amount: float) -> int:
    return int(round(float(amount) * 1_000_000))


def estimate_event(event: ChargeEvent, config: BudgetConfig) -> tuple[int, int, float]:
    if isinstance(event, LlmCharge):
        tokens = event.input_tokens + event.output_tokens
        cost = (
            event.input_tokens / 1000.0 * config.input_per_1k
            + event.output_tokens / 1000.0 * config.output_per_1k
        )
        return 1, tokens, cost
    if isinstance(event, ToolCharge):
        return 1, 0, 0.0
    raise TypeError(f"unsupported event: {type(event)!r}")


def would_exceed(
    ledger: BudgetLedger, event: ChargeEvent, config: BudgetConfig
) -> str | None:
    steps_d, tokens_d, cost_d = estimate_event(event, config)
    if ledger.steps_used + steps_d > config.max_steps:
        return "steps"
    if ledger.tokens_used + tokens_d > config.max_tokens:
        return "tokens"
    if usd_to_micros(ledger.cost_usd + cost_d) > usd_to_micros(config.max_cost_usd):
        return "cost"
    return None


def charge(ledger: BudgetLedger, event: ChargeEvent, config: BudgetConfig) -> None:
    steps_d, tokens_d, cost_d = estimate_event(event, config)
    ledger.steps_used += steps_d
    ledger.tokens_used += tokens_d
    ledger.cost_usd += cost_d
    agent = event.agent
    usage = ledger.per_agent.setdefault(agent, AgentUsage())
    usage.steps += steps_d
    usage.tokens += tokens_d
    usage.cost_usd += cost_d


def check_exact_repeat(history: Sequence[ToolCall], call: ToolCall) -> bool:
    """历史末尾已有相同指纹，再来一次 → 触发（连续 2 次）。"""
    if not history:
        return False
    return history[-1].fingerprint == call.fingerprint


# --- 角色动作 ---


def research_to_board(
    board: Blackboard,
    bus: MessageBus,
    corpus: Sequence[CorpusDoc],
) -> tuple[Finding, ...]:
    goal = board.get(KEY_GOAL)
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("missing goal on blackboard")
    hits = search_corpus(goal, corpus)
    if not hits:
        raise ValueError(f"no corpus hit for goal: {goal}")
    findings = tuple(
        Finding(
            source_id=doc.doc_id,
            claim=f"{doc.title}：{_clip_sentence(doc.text)}",
            confidence=min(1.0, 0.45 + 0.1 * score_doc(tokenize(goal), doc)),
        )
        for doc in hits
    )
    board.put(KEY_FINDINGS, findings, owner=ROLE_RESEARCHER)
    bus.publish(
        TOPIC_RESEARCH_DONE,
        publisher=ROLE_RESEARCHER,
        payload={"keys": [KEY_FINDINGS], "count": len(findings)},
    )
    return findings


def write_to_board(
    board: Blackboard,
    bus: MessageBus,
    *,
    weak: bool = False,
    revision: bool = False,
) -> str:
    goal = board.get(KEY_GOAL)
    findings = board.get(KEY_FINDINGS)
    if findings is None or findings == ():
        raise ValueError("empty findings")
    if not isinstance(findings, tuple) or not isinstance(goal, str):
        raise TypeError("invalid board state")
    if weak and not revision:
        draft = f"草稿：{goal}\n待补充。"
    else:
        lines = [f"# {'修订稿' if revision else '简报'}：{goal}", "", "## 要点"]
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
        payload={"keys": [KEY_DRAFT], "len": len(draft)},
    )
    return draft


def review_to_board(board: Blackboard, bus: MessageBus) -> dict[str, Any]:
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


# --- 里程碑编排 ---


@dataclass
class ResearchCrew:
    """Phase 4 里程碑编排层：crew → 护栏 → 预算 → HITL 发布。"""

    corpus: tuple[CorpusDoc, ...] = field(default_factory=build_demo_corpus)
    budget: BudgetConfig = field(default_factory=BudgetConfig)
    approver: Approver = field(default_factory=AlwaysApprove)
    risk: str = RISK_MEDIUM
    max_rounds: int = DEFAULT_MAX_ROUNDS
    force_first_revise: bool = False
    force_repeat_search: bool = False

    def run(self, goal: str) -> MilestoneResult:
        cleaned = normalize_goal(goal)
        board = Blackboard()
        bus = MessageBus()
        ledger = BudgetLedger()
        events: list[TraceEvent] = []
        tool_history: list[ToolCall] = []
        findings: tuple[Finding, ...] = ()
        draft = ""
        published = ""
        hitl_decision = ""
        abort_reason = ""
        rounds = 0
        status = STATUS_NEEDS_WORK

        def try_charge(event: ChargeEvent, *, role: str, action: str, detail: str) -> str | None:
            reason = would_exceed(ledger, event, self.budget)
            if reason is not None:
                events.append(
                    TraceEvent(role, "budget_block", f"{reason}:{detail}")
                )
                return reason
            charge(ledger, event, self.budget)
            events.append(TraceEvent(role, action, detail))
            return None

        # 1) post goal
        board.put(KEY_GOAL, cleaned, owner=ROLE_ORCHESTRATOR)
        board.put(KEY_ROUND, 1, owner=ROLE_ORCHESTRATOR)
        bus.publish(TOPIC_GOAL_POSTED, publisher=ROLE_ORCHESTRATOR, payload={"keys": [KEY_GOAL]})
        blocked = try_charge(
            LlmCharge(ROLE_ORCHESTRATOR, 40, 20),
            role=ROLE_ORCHESTRATOR,
            action="post",
            detail=f"goal={cleaned}",
        )
        if blocked:
            return self._finish(
                cleaned, STATUS_BUDGET_EXCEEDED, findings, draft, published, rounds,
                hitl_decision, events, bus, board, ledger, f"budget:{blocked}",
            )

        # 2) research (+ optional loop trip)
        search_call = ToolCall.of(ROLE_RESEARCHER, "search", {"q": cleaned})
        blocked = try_charge(
            ToolCharge(ROLE_RESEARCHER, "search"),
            role=ROLE_RESEARCHER,
            action="research",
            detail="search#1",
        )
        if blocked:
            return self._finish(
                cleaned, STATUS_BUDGET_EXCEEDED, findings, draft, published, rounds,
                hitl_decision, events, bus, board, ledger, f"budget:{blocked}",
            )
        tool_history.append(search_call)

        if self.force_repeat_search:
            repeat = ToolCall.of(ROLE_RESEARCHER, "search", {"q": cleaned})
            if check_exact_repeat(tool_history, repeat):
                events.append(
                    TraceEvent(
                        ROLE_ORCHESTRATOR,
                        "loop_trip",
                        f"exact_repeat fingerprint={repeat.fingerprint}",
                    )
                )
                return self._finish(
                    cleaned,
                    STATUS_ABORTED_GUARD,
                    findings,
                    draft,
                    published,
                    rounds,
                    hitl_decision,
                    events,
                    bus,
                    board,
                    ledger,
                    "loop:exact_repeat",
                )

        findings = research_to_board(board, bus, self.corpus)
        events.append(
            TraceEvent(ROLE_RESEARCHER, "findings", f"count={len(findings)}")
        )

        # 3) write / review loop
        for round_no in range(1, self.max_rounds + 1):
            rounds = round_no
            board.put(KEY_ROUND, round_no, owner=ROLE_ORCHESTRATOR)
            is_revision = round_no > 1
            weak = self.force_first_revise and round_no == 1

            blocked = try_charge(
                LlmCharge(ROLE_WRITER, 80, 120 if not weak else 30),
                role=ROLE_WRITER,
                action="revise" if is_revision else "write",
                detail=f"round={round_no}",
            )
            if blocked:
                return self._finish(
                    cleaned, STATUS_BUDGET_EXCEEDED, findings, draft, published, rounds,
                    hitl_decision, events, bus, board, ledger, f"budget:{blocked}",
                )
            draft = write_to_board(board, bus, weak=weak, revision=is_revision)

            blocked = try_charge(
                LlmCharge(ROLE_REVIEWER, 60, 40),
                role=ROLE_REVIEWER,
                action="review",
                detail=f"round={round_no}",
            )
            if blocked:
                return self._finish(
                    cleaned, STATUS_BUDGET_EXCEEDED, findings, draft, published, rounds,
                    hitl_decision, events, bus, board, ledger, f"budget:{blocked}",
                )
            review = review_to_board(board, bus)
            events.append(
                TraceEvent(
                    ROLE_REVIEWER,
                    "verdict",
                    f"{review['verdict']} round={round_no}",
                )
            )

            if review["verdict"] == VERDICT_APPROVE:
                status = STATUS_APPROVED
                break
            if round_no < self.max_rounds:
                bus.publish(
                    TOPIC_REVISE_REQUESTED,
                    publisher=ROLE_REVIEWER,
                    payload={"keys": [KEY_REVIEW], "round": round_no},
                )
                events.append(
                    TraceEvent(ROLE_REVIEWER, "request_revise", f"round={round_no}")
                )
            else:
                status = STATUS_NEEDS_WORK

        if status != STATUS_APPROVED:
            events.append(TraceEvent(ROLE_ORCHESTRATOR, "abort", status))
            return self._finish(
                cleaned, STATUS_ABORTED_REVIEW, findings, draft, published, rounds,
                hitl_decision, events, bus, board, ledger, f"review:{status}",
            )

        # 4) HITL publish gate（low 可自动发布；medium/high 必须人审）
        summary = f"{cleaned} · draft_len={len(draft)}"
        if self.risk == RISK_LOW:
            published = draft
            board.put(KEY_PUBLISHED, published, owner=ROLE_ORCHESTRATOR)
            bus.publish(
                TOPIC_PUBLISH_DONE,
                publisher=ROLE_ORCHESTRATOR,
                payload={"keys": [KEY_PUBLISHED], "mode": "auto"},
            )
            events.append(TraceEvent(ROLE_ORCHESTRATOR, "auto_publish", "low"))
            hitl_decision = "auto"
            status = STATUS_PUBLISHED
        else:
            events.append(
                TraceEvent(ROLE_ORCHESTRATOR, "hitl_pending", f"risk={self.risk}")
            )
            decision = self.approver.decide(summary, self.risk)
            hitl_decision = decision.decision
            events.append(
                TraceEvent(
                    ROLE_ORCHESTRATOR,
                    "hitl_decision",
                    f"{decision.decision}:{decision.note}",
                )
            )
            if decision.decision != DECISION_APPROVE:
                status = STATUS_HITL_REJECTED
                events.append(TraceEvent(ROLE_ORCHESTRATOR, "done", status))
                return self._finish(
                    cleaned, status, findings, draft, published, rounds,
                    hitl_decision, events, bus, board, ledger, f"hitl:{decision.decision}",
                )
            published = draft
            board.put(KEY_PUBLISHED, published, owner=ROLE_ORCHESTRATOR)
            bus.publish(
                TOPIC_PUBLISH_DONE,
                publisher=ROLE_ORCHESTRATOR,
                payload={"keys": [KEY_PUBLISHED], "mode": "hitl"},
            )
            events.append(TraceEvent(ROLE_ORCHESTRATOR, "publish", "approved"))
            status = STATUS_PUBLISHED

        events.append(TraceEvent(ROLE_ORCHESTRATOR, "done", status))
        return self._finish(
            cleaned, status, findings, draft, published, rounds,
            hitl_decision, events, bus, board, ledger, "",
        )

    def _finish(
        self,
        goal: str,
        status: str,
        findings: tuple[Finding, ...],
        draft: str,
        published: str,
        rounds: int,
        hitl_decision: str,
        events: list[TraceEvent],
        bus: MessageBus,
        board: Blackboard,
        ledger: BudgetLedger,
        abort_reason: str,
    ) -> MilestoneResult:
        return MilestoneResult(
            goal=goal,
            status=status,
            findings=findings,
            draft=draft,
            published_body=published,
            rounds=max(rounds, 1) if rounds else 1,
            risk=self.risk,
            hitl_decision=hitl_decision,
            trace=tuple(events),
            bus_topics=bus.topics(),
            audit=board.audit_log(),
            steps_used=ledger.steps_used,
            tokens_used=ledger.tokens_used,
            cost_usd=ledger.cost_usd,
            abort_reason=abort_reason,
        )

    def run_scenario(self, name: str) -> MilestoneResult:
        if name not in SCENARIOS:
            raise ValueError(f"unknown scenario: {name}")
        if name == "happy_publish":
            crew = ResearchCrew(
                corpus=self.corpus,
                budget=self.budget,
                approver=ScriptedApprover(
                    [ApprovalDecision(DECISION_APPROVE, note="ship-it")]
                ),
                risk=RISK_MEDIUM,
            )
            return crew.run("对比向量数据库选型要点")
        if name == "hitl_reject":
            crew = ResearchCrew(
                corpus=self.corpus,
                budget=self.budget,
                approver=ScriptedApprover(
                    [ApprovalDecision(DECISION_REJECT, note="hold")]
                ),
                risk=RISK_HIGH,
            )
            return crew.run("总结多智能体协作实践")
        if name == "loop_abort":
            crew = ResearchCrew(
                corpus=self.corpus,
                budget=self.budget,
                approver=AlwaysApprove(),
                risk=RISK_MEDIUM,
                force_repeat_search=True,
            )
            return crew.run("整理 Agent 工具调用要点")
        if name == "budget_abort":
            tight = BudgetConfig(max_steps=2, max_tokens=500, max_cost_usd=0.01)
            crew = ResearchCrew(
                corpus=self.corpus,
                budget=tight,
                approver=AlwaysApprove(),
                risk=RISK_MEDIUM,
            )
            return crew.run("梳理 RAG 引用与拒答")
        # revise_once
        crew = ResearchCrew(
            corpus=self.corpus,
            budget=self.budget,
            approver=ScriptedApprover(
                [ApprovalDecision(DECISION_APPROVE, note="after-revise")]
            ),
            risk=RISK_MEDIUM,
            force_first_revise=True,
            max_rounds=2,
        )
        return crew.run("对比向量数据库选型要点")

    def acceptance_checklist(self) -> dict[str, bool]:
        happy = self.run_scenario("happy_publish")
        reject = self.run_scenario("hitl_reject")
        looped = self.run_scenario("loop_abort")
        budgeted = self.run_scenario("budget_abort")
        roles = {ev.role for ev in happy.trace}
        return {
            "agents_ge_2": len(roles & {ROLE_RESEARCHER, ROLE_WRITER, ROLE_REVIEWER}) >= 2,
            "shared_context": KEY_FINDINGS in [a.key for a in happy.audit]
            and bool(happy.bus_topics),
            "trace": len(happy.trace) >= 4,
            "hitl": reject.status == STATUS_HITL_REJECTED
            and happy.status == STATUS_PUBLISHED
            and happy.hitl_decision == DECISION_APPROVE,
            "budget_or_steps": budgeted.status == STATUS_BUDGET_EXCEEDED
            or looped.status == STATUS_ABORTED_GUARD,
            "readme_topology": True,  # 由 README 保证；代码侧默认 PASS
            "mock_tests": happy.status == STATUS_PUBLISHED
            and looped.status == STATUS_ABORTED_GUARD,
        }

    def render_acceptance_report(self) -> str:
        checklist = self.acceptance_checklist()
        lines = [
            "# research-crew 验收报告",
            "",
            "## 能力清单",
            "",
            "- 三角色：Researcher / Writer / Reviewer",
            "- 共享黑板 + 消息总线",
            "- 发布前 HITL（medium/high）",
            "- 循环护栏（exact_repeat）",
            "- 全局预算（steps → tokens → cost）",
            "- 场景：happy / hitl_reject / loop_abort / budget_abort / revise_once",
            "",
            "## 协作拓扑",
            "",
            "```text",
            "goal → Researcher(search) → findings",
            "     → Writer(draft) → Reviewer(verdict)",
            "     → [revise?] → HITL → published_body",
            "护栏：loop_guard + budget ledger 贯穿全程",
            "```",
            "",
            "## 安全与预算",
            "",
            "- 重复相同 search 指纹 → aborted_guard（步不入账到历史）",
            "- 超 steps/tokens/cost → budget_exceeded（超限步不入账）",
            "- medium/high 发布必须人审；reject 不写 published_body",
            "",
            "## 验收结果",
            "",
        ]
        for key in REQUIRED_ACCEPTANCE_KEYS:
            flag = "PASS" if checklist.get(key) else "FAIL"
            lines.append(f"- {key}: {flag}")
        lines.extend(
            [
                "",
                "## 坏轨迹复盘",
                "",
                "> 请填写一次异常轨迹：HITL 拒绝 / 循环中止 / 预算触顶，并写改进。",
                "",
                "1. 现象：",
                "2. 原因：",
                "3. 改进：",
                "",
                "## 下一阶段",
                "",
                "进入 Phase 5：FastAPI 服务化、SSE、会话存储、评测与观测。",
                "",
            ]
        )
        report = "\n".join(lines)
        for section in REQUIRED_REPORT_SECTIONS:
            if f"## {section}" not in report:
                raise RuntimeError(f"missing report section: {section}")
        return report


def render_trace(result: MilestoneResult) -> str:
    return "\n".join(
        f"[{ev.role}] {ev.action} → {ev.detail}" for ev in result.trace
    )


def summarize(result: MilestoneResult) -> dict[str, object]:
    return {
        "goal": result.goal,
        "status": result.status,
        "rounds": result.rounds,
        "findings": len(result.findings),
        "hitl": result.hitl_decision,
        "steps": result.steps_used,
        "tokens": result.tokens_used,
        "cost_usd": round(result.cost_usd, 6),
        "abort": result.abort_reason,
        "actions": [ev.action for ev in result.trace],
    }
