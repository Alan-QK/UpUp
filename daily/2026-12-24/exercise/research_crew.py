"""Day 80 练习：里程碑 research-crew 编排层。

把 Phase 4 积木收成可演示作品：
三角色协作 + 黑板/总线 + HITL 发布门 + 循环护栏 + 成本预算 + 演示场景。

请完成 ResearchCrew 中的 TODO，使 tests/ 全部通过。
积木函数（黑板/检索/写稿/审校/预算/护栏）已给出，今日勿改。
全程只用标准库 + pytest——不调用 LLM。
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
        """编排主链路。

        TODO：按顺序实现
        1) normalize_goal → 黑板 put goal → bus publish goal.posted
           （用 LlmCharge 记账；超限 → STATUS_BUDGET_EXCEEDED）
        2) Researcher search：ToolCharge + ToolCall；若 force_repeat_search
           且 check_exact_repeat → STATUS_ABORTED_GUARD（记 loop_trip）
           否则 research_to_board
        3) Writer/Reviewer 循环（max_rounds）：
           write_to_board / review_to_board；force_first_revise 首轮 weak
           approve → 离开；revise → request_revise；轮次耗尽 → aborted_review
        4) HITL：risk==low 可 auto_publish；否则 approver.decide
           approve → 写 published_body + publish.done
           否则 STATUS_HITL_REJECTED（不写 published_body）
        可用 _finish(...) 统一打包 MilestoneResult。
        """
        raise NotImplementedError("TODO: implement ResearchCrew.run")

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
        """按场景名构造配置并调用 run。

        TODO：
        - 未知 name → ValueError("unknown scenario: ...")
        - happy_publish：medium + ScriptedApprover(approve) + 目标「对比向量数据库选型要点」
        - hitl_reject：high + ScriptedApprover(reject) + 「总结多智能体协作实践」
        - loop_abort：force_repeat_search=True + 「整理 Agent 工具调用要点」
        - budget_abort：BudgetConfig(max_steps=2, ...) + 「梳理 RAG 引用与拒答」
        - revise_once：force_first_revise=True, max_rounds=2 + approve
        """
        raise NotImplementedError("TODO: implement ResearchCrew.run_scenario")

    def acceptance_checklist(self) -> dict[str, bool]:
        """对照 Phase 4 验收键返回 PASS/FAIL。

        TODO：跑 happy / hitl_reject / loop_abort / budget_abort，
        填充 REQUIRED_ACCEPTANCE_KEYS 中每一项。
        """
        raise NotImplementedError("TODO: implement ResearchCrew.acceptance_checklist")

    def render_acceptance_report(self) -> str:
        """输出含 REQUIRED_REPORT_SECTIONS 的 Markdown 报告。

        TODO：必须包含全部二级标题；验收结果逐项 PASS/FAIL。
        """
        raise NotImplementedError("TODO: implement ResearchCrew.render_acceptance_report")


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
