"""Day 75 练习：周挑战 · 三角色协作（研究 + 写作 + 审校）。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐；Blackboard / MessageBus 骨架可对照 Day 74
- 先实现语料检索 → research_to_board
- 再实现 write_to_board（支持 weak / revision）与 review_to_board
- 最后用 run_crew 串起 revise 闭环并写报告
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
    action: str  # put | overwrite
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
    status: str  # approved | needs_work | rejected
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
    # TODO: 实现规范化与最短长度校验
    raise NotImplementedError


def preview_value(value: Any, *, limit: int = 48) -> str:
    """任意值压成短预览（审计用）。Finding 元组优先展示 source_id。"""
    # TODO: 实现预览截断
    raise NotImplementedError


class Blackboard:
    """带归属与审计的共享 KV。"""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._audit: list[AuditEntry] = []

    def put(self, key: str, value: Any, *, owner: str) -> AuditEntry:
        # TODO: 首次 put / 再次 overwrite；写审计
        raise NotImplementedError

    def get(self, key: str, default: Any = None) -> Any:
        # TODO: 读取
        raise NotImplementedError

    def keys(self) -> tuple[str, ...]:
        # TODO: 返回当前 keys
        raise NotImplementedError

    def audit_log(self) -> tuple[AuditEntry, ...]:
        # TODO: 返回审计副本
        raise NotImplementedError


Subscriber = Callable[[BusMessage], None]


class MessageBus:
    """最小 pub/sub 总线。"""

    def __init__(self) -> None:
        self._subs: dict[str, list[Subscriber]] = {}
        self._history: list[BusMessage] = []

    def subscribe(self, topic: str, handler: Subscriber) -> None:
        # TODO: 订阅（同 handler 去重）
        raise NotImplementedError

    def publish(
        self,
        topic: str,
        *,
        publisher: str,
        payload: dict[str, Any] | None = None,
    ) -> BusMessage:
        # TODO: 记 history 并通知订阅者
        raise NotImplementedError

    def history(self) -> tuple[BusMessage, ...]:
        # TODO: 返回历史
        raise NotImplementedError

    def topics(self) -> tuple[str, ...]:
        # TODO: history 出现过的 topic + 仅订阅未发过的
        raise NotImplementedError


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
    """固定演示语料（已给齐，勿改 doc_id）。"""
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
    # TODO: 实现打分（可对照 Day 72）
    raise NotImplementedError


def search_corpus(
    topic: str,
    corpus: Sequence[CorpusDoc],
    *,
    min_score: int = DEFAULT_MIN_SCORE,
    limit: int = MAX_FINDINGS,
) -> tuple[CorpusDoc, ...]:
    """按分数降序返回命中文档。"""
    # TODO: tokenize → score → 排序截断
    raise NotImplementedError


def research_to_board(
    board: Blackboard,
    bus: MessageBus,
    corpus: Sequence[CorpusDoc],
) -> tuple[Finding, ...]:
    """研究员：检索语料 → 写 findings → publish research.done。"""
    # TODO: 读 goal；无命中抛错；Finding 写入黑板
    raise NotImplementedError


def write_to_board(
    board: Blackboard,
    bus: MessageBus,
    *,
    weak: bool = False,
    revision: bool = False,
) -> str:
    """写作者：读 findings，写 draft。

    weak=True 且非 revision：故意短稿（缺「## 来源」）。
    revision=True：标题用「修订稿」，必须含要点与来源节。
    """
    # TODO: 实现成稿规则
    raise NotImplementedError


def review_to_board(board: Blackboard, bus: MessageBus) -> dict[str, Any]:
    """审校者：读 draft，写 review，不直接改稿。

    规则：
    - len(draft) < MIN_DRAFT_LEN → revise (draft_too_short)
    - 缺「## 来源」→ revise (missing_sources_section)
    - findings 的 source_id 未出现在 draft → revise (missing_source_ids)
    - 否则 approve
    """
    # TODO: 实现审校与总线发布
    raise NotImplementedError


def run_crew(
    goal: str,
    *,
    corpus: Sequence[CorpusDoc] | None = None,
    force_first_revise: bool = False,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
) -> CrewResult:
    """编排：post → research → write → review → (revise 循环) → done。

    force_first_revise=True 时首轮故意弱稿，验证审校打回后改稿。
    成功 happy path 的 trace actions 形如：
      post, research, write, review, done
    打回一次的形如：
      post, research, write, review, request_revise, revise, review, done
    """
    # TODO: 串起三角色与 max_rounds 闭环
    raise NotImplementedError


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 打成多行文本。"""
    # TODO: "[role] action → detail"
    raise NotImplementedError


def summarize_crew(result: CrewResult) -> dict[str, object]:
    """结构化摘要。"""
    # TODO: 返回 goal/status/rounds/findings_count/source_ids/...
    raise NotImplementedError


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
    # TODO: 默认跑四条 happy + 一条 force_first_revise；含 REQUIRED_REPORT_SECTIONS
    raise NotImplementedError
