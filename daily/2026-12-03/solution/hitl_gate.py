"""参考实现：请先自己完成 exercise/ 再对照。

Day 76 · HITL 审批节点（发布前人工确认）
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, Sequence

# --- 风险 / 决策 / 状态 ---

RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"
VALID_RISKS = frozenset({RISK_LOW, RISK_MEDIUM, RISK_HIGH})

DECISION_APPROVE = "approve"
DECISION_REJECT = "reject"
DECISION_REQUEST_CHANGES = "request_changes"
DECISION_TIMEOUT = "timeout"
VALID_DECISIONS = frozenset(
    {
        DECISION_APPROVE,
        DECISION_REJECT,
        DECISION_REQUEST_CHANGES,
        DECISION_TIMEOUT,
    }
)

STATUS_DRAFT = "draft"
STATUS_PENDING_HITL = "pending_hitl"
STATUS_PUBLISHED = "published"
STATUS_REJECTED = "rejected"
STATUS_NEEDS_CHANGES = "needs_changes"
STATUS_TIMED_OUT = "timed_out"
STATUS_ABORTED = "aborted"  # 自动审校未过，不到 HITL

MIN_TITLE_LEN = 4
MIN_BODY_LEN = 40
MIN_SOURCE_SECTION = "## 来源"
DEFAULT_AUTO_PUBLISH_LOW = True

REQUIRED_REPORT_SECTIONS = (
    "何为发布前 HITL",
    "与 Day59 工具确认的差别",
    "风险策略",
    "今日演示统计",
    "明日预告",
)


@dataclass(frozen=True)
class ReleasePacket:
    """待发布内容包。"""

    title: str
    body: str
    risk: str
    author: str = "writer"

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or len(self.title.strip()) < MIN_TITLE_LEN:
            raise ValueError(f"title must be str with len >= {MIN_TITLE_LEN}")
        if not isinstance(self.body, str) or len(self.body.strip()) < MIN_BODY_LEN:
            raise ValueError(f"body must be str with len >= {MIN_BODY_LEN}")
        if self.risk not in VALID_RISKS:
            raise ValueError(f"invalid risk: {self.risk}")
        if not isinstance(self.author, str) or not self.author.strip():
            raise ValueError("author must be non-empty str")


@dataclass(frozen=True)
class AutoReviewResult:
    """自动审校结果（机器门禁）。"""

    ok: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class ApprovalRequest:
    """发给人的发布审批请求。"""

    packet_title: str
    risk: str
    summary: str
    reason: str


@dataclass(frozen=True)
class ApprovalDecision:
    """人的审批决策。"""

    decision: str
    note: str = ""

    def __post_init__(self) -> None:
        if self.decision not in VALID_DECISIONS:
            raise ValueError(f"invalid decision: {self.decision}")
        if not isinstance(self.note, str):
            raise TypeError("note must be str")


@dataclass(frozen=True)
class ApprovalRecord:
    """一次 HITL 审批轨迹。"""

    request: ApprovalRequest
    decision: ApprovalDecision


@dataclass(frozen=True)
class TraceEvent:
    """流水线一步痕迹。"""

    action: str
    detail: str = ""


@dataclass(frozen=True)
class PublishResult:
    """一次发布流水线结果。"""

    packet: ReleasePacket
    status: str
    auto_review: AutoReviewResult
    hitl_required: bool
    approvals: tuple[ApprovalRecord, ...]
    trace: tuple[TraceEvent, ...]
    published_body: str = ""


class Approver(Protocol):
    """人工审批钩子协议。"""

    def decide(self, request: ApprovalRequest) -> ApprovalDecision: ...


@dataclass
class ScriptedApprover:
    """按队列返回决策，便于单测 / Demo。队列耗尽 → timeout。"""

    decisions: list[ApprovalDecision] = field(default_factory=list)
    _calls: int = 0

    def decide(self, request: ApprovalRequest) -> ApprovalDecision:
        self._calls += 1
        if not self.decisions:
            return ApprovalDecision(DECISION_TIMEOUT, note="no scripted decision left")
        return self.decisions.pop(0)

    @property
    def call_count(self) -> int:
        return self._calls


@dataclass(frozen=True)
class PublishPolicy:
    """发布策略：哪些风险必须过人审；low 是否可自动发布。"""

    require_hitl: frozenset[str] = frozenset({RISK_MEDIUM, RISK_HIGH})
    auto_publish_low: bool = DEFAULT_AUTO_PUBLISH_LOW

    def __post_init__(self) -> None:
        if not self.require_hitl.issubset(VALID_RISKS):
            raise ValueError("require_hitl contains invalid risk")
        if not isinstance(self.auto_publish_low, bool):
            raise TypeError("auto_publish_low must be bool")

    def needs_hitl(self, risk: str) -> bool:
        if risk not in VALID_RISKS:
            raise ValueError(f"invalid risk: {risk}")
        if risk in self.require_hitl:
            return True
        # low 且不允许自动发布 → 也要 HITL
        if risk == RISK_LOW and not self.auto_publish_low:
            return True
        return False


def normalize_text(text: str) -> str:
    """压缩空白。"""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    return " ".join(text.split()).strip()


def preview(text: str, limit: int = 48) -> str:
    """短预览。"""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    flat = normalize_text(text)
    if len(flat) <= limit:
        return flat
    return flat[:limit].rstrip() + "…"


def auto_review(packet: ReleasePacket) -> AutoReviewResult:
    """机器门禁：长度 + 来源小节。不过则不到 HITL。"""
    reasons: list[str] = []
    body = packet.body.strip()
    if len(body) < MIN_BODY_LEN:
        reasons.append(f"body too short (< {MIN_BODY_LEN})")
    if MIN_SOURCE_SECTION not in packet.body:
        reasons.append(f"missing section {MIN_SOURCE_SECTION}")
    # high 风险额外要求标题含「发布」或「公告」类信号（演示用启发式）
    if packet.risk == RISK_HIGH:
        title_l = packet.title.lower()
        markers = ("发布", "公告", "通知", "release", "announce")
        if not any(m in packet.title or m in title_l for m in markers):
            reasons.append("high risk title should signal publish/announce intent")
    return AutoReviewResult(ok=len(reasons) == 0, reasons=tuple(reasons))


def build_approval_request(
    packet: ReleasePacket,
    *,
    reason: str = "publish requires human confirmation",
) -> ApprovalRequest:
    """构造审批请求。"""
    summary = f"{packet.title} · {preview(packet.body, 36)} · author={packet.author}"
    return ApprovalRequest(
        packet_title=packet.title,
        risk=packet.risk,
        summary=summary,
        reason=reason,
    )


def apply_decision(decision: ApprovalDecision) -> str:
    """决策 → 终态映射。"""
    mapping = {
        DECISION_APPROVE: STATUS_PUBLISHED,
        DECISION_REJECT: STATUS_REJECTED,
        DECISION_REQUEST_CHANGES: STATUS_NEEDS_CHANGES,
        DECISION_TIMEOUT: STATUS_TIMED_OUT,
    }
    try:
        return mapping[decision.decision]
    except KeyError as exc:
        raise ValueError(f"invalid decision: {decision.decision}") from exc


def run_publish_pipeline(
    packet: ReleasePacket,
    approver: Approver,
    *,
    policy: PublishPolicy | None = None,
) -> PublishResult:
    """草稿 → 自动审校 →（可选 HITL）→ 发布/拒绝/改稿/超时。"""
    policy = policy or PublishPolicy()
    trace: list[TraceEvent] = [
        TraceEvent("intake", f"risk={packet.risk} title={preview(packet.title, 24)}")
    ]

    review = auto_review(packet)
    if not review.ok:
        trace.append(TraceEvent("auto_review_fail", "; ".join(review.reasons)))
        trace.append(TraceEvent("abort", STATUS_ABORTED))
        return PublishResult(
            packet=packet,
            status=STATUS_ABORTED,
            auto_review=review,
            hitl_required=False,
            approvals=(),
            trace=tuple(trace),
        )

    trace.append(TraceEvent("auto_review_pass", "ok"))

    need_hitl = policy.needs_hitl(packet.risk)
    if not need_hitl:
        trace.append(TraceEvent("auto_publish", f"low risk auto-publish"))
        trace.append(TraceEvent("done", STATUS_PUBLISHED))
        return PublishResult(
            packet=packet,
            status=STATUS_PUBLISHED,
            auto_review=review,
            hitl_required=False,
            approvals=(),
            trace=tuple(trace),
            published_body=packet.body,
        )

    trace.append(TraceEvent("pending_hitl", f"risk={packet.risk}"))
    request = build_approval_request(packet)
    decision = approver.decide(request)
    record = ApprovalRecord(request=request, decision=decision)
    status = apply_decision(decision)
    trace.append(
        TraceEvent(
            "hitl_decision",
            f"{decision.decision}:{preview(decision.note, 24) or '-'}",
        )
    )

    published_body = packet.body if status == STATUS_PUBLISHED else ""
    if status == STATUS_PUBLISHED:
        trace.append(TraceEvent("publish", packet.title))
    trace.append(TraceEvent("done", status))

    return PublishResult(
        packet=packet,
        status=status,
        auto_review=review,
        hitl_required=True,
        approvals=(record,),
        trace=tuple(trace),
        published_body=published_body,
    )


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 渲成可读文本。"""
    lines: list[str] = []
    for i, ev in enumerate(trace, start=1):
        extra = f" · {ev.detail}" if ev.detail else ""
        lines.append(f"{i}. {ev.action}{extra}")
    return "\n".join(lines)


def summarize_result(result: PublishResult) -> dict[str, Any]:
    """结构化摘要，便于 main / 测试。"""
    decision = result.approvals[0].decision.decision if result.approvals else ""
    return {
        "title": result.packet.title,
        "risk": result.packet.risk,
        "status": result.status,
        "hitl_required": result.hitl_required,
        "auto_ok": result.auto_review.ok,
        "decision": decision,
        "trace_actions": [e.action for e in result.trace],
        "published": bool(result.published_body),
    }


def build_demo_packets() -> tuple[ReleasePacket, ...]:
    """四条演示包：low 自动发布 / medium 批准 / high 拒绝 / 自动审校失败。"""
    good_body = (
        "本文总结多智能体发布前人工确认的最小闭环。\n\n"
        "## 来源\n"
        "- day76-hitl\n"
        "- research-crew-notes\n"
    )
    # 长度够，但缺「## 来源」→ 构造可通过，auto_review 失败
    weak_body = (
        "这是一篇故意缺少来源小节的残缺草稿，用来演示自动审校失败时"
        "不应进入 HITL，避免无意义打扰审批人。"
    )
    return (
        ReleasePacket(
            title="低风险内部笔记同步",
            body=good_body,
            risk=RISK_LOW,
            author="writer",
        ),
        ReleasePacket(
            title="对外博客：HITL 节点说明",
            body=good_body + "补充：medium 风险默认必须过人审。\n",
            risk=RISK_MEDIUM,
            author="writer",
        ),
        ReleasePacket(
            title="正式发布：产品变更公告",
            body=good_body + "高风险对外公告，需人工批准后才能上线。\n",
            risk=RISK_HIGH,
            author="writer",
        ),
        ReleasePacket(
            title="残缺草稿示例",
            body=weak_body,
            risk=RISK_MEDIUM,
            author="writer",
        ),
    )


def build_demo_approver() -> ScriptedApprover:
    """Demo 默认：medium 批准、high 拒绝；其余不触发或 timeout。"""
    return ScriptedApprover(
        decisions=[
            ApprovalDecision(DECISION_APPROVE, note="内容准确，允许发布"),
            ApprovalDecision(DECISION_REJECT, note="对外口径未对齐，驳回"),
        ]
    )


def run_demo_suite(
    *,
    policy: PublishPolicy | None = None,
    approver: ScriptedApprover | None = None,
) -> list[PublishResult]:
    """跑演示包套件。"""
    policy = policy or PublishPolicy()
    approver = approver or build_demo_approver()
    results: list[PublishResult] = []
    for packet in build_demo_packets():
        results.append(run_publish_pipeline(packet, approver, policy=policy))
    return results


def render_hitl_report(results: Sequence[PublishResult] | None = None) -> str:
    """学习报告。"""
    results = list(results) if results is not None else run_demo_suite()
    lines = [
        "# Day 76 学习报告｜HITL 审批节点",
        "",
        "## 何为发布前 HITL",
        "自动审校通过后，对外发布前暂停等人确认；批准才真正 publish。",
        "",
        "## 与 Day59 工具确认的差别",
        "Day59 卡在「危险工具调用前」；Day76 卡在「内容发布门」。一层防副作用，一层防对外事故。",
        "",
        "## 风险策略",
        f"- low：默认 auto_publish_low={DEFAULT_AUTO_PUBLISH_LOW} 可跳过 HITL",
        "- medium / high：必须 HITL（approve / reject / request_changes / timeout）",
        "- 自动审校失败 → aborted，不到人审（避免打扰）",
        "",
        "## 今日演示统计",
    ]
    for r in results:
        sm = summarize_result(r)
        lines.append(
            f"- [{sm['risk']}] {sm['title']} → {sm['status']} "
            f"(hitl={sm['hitl_required']}, decision={sm['decision'] or '-'})"
        )
    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 77｜冲突与循环检测：防止多智能体重复工具调用与互相打架。",
            "",
        ]
    )
    text = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in text:
            raise RuntimeError(f"missing report section: {section}")
    return text
