"""Day 74 练习：共享黑板 / 消息总线。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐
- 先实现 Blackboard（put/get/audit）
- 再实现 MessageBus（subscribe/publish/history）
- 最后用 run_collaboration 串三角色并写报告
"""

from __future__ import annotations

from dataclasses import dataclass, field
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
class CollaborationResult:
    """一次三角色协作的总结果。"""

    goal: str
    findings: tuple[str, ...]
    draft: str
    review: dict[str, Any]
    status: str  # ok | rejected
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
    # TODO
    raise NotImplementedError


def preview_value(value: Any, *, limit: int = 48) -> str:
    """把任意值压成短预览字符串（审计用）。"""
    # TODO
    raise NotImplementedError


class Blackboard:
    """带归属与审计的共享 KV。

    规则：
    - put(key, value, owner)：owner 必填；首写 action=put，覆盖 action=overwrite
    - get(key, default=None)：缺键返回 default
    - keys() / snapshot() / audit_log()：只读视图
    """

    def __init__(self) -> None:
        # TODO：初始化内部存储
        raise NotImplementedError

    def put(self, key: str, value: Any, *, owner: str) -> AuditEntry:
        # TODO
        raise NotImplementedError

    def get(self, key: str, default: Any = None) -> Any:
        # TODO
        raise NotImplementedError

    def keys(self) -> tuple[str, ...]:
        # TODO
        raise NotImplementedError

    def snapshot(self) -> dict[str, Any]:
        # TODO：返回当前事实的浅拷贝
        raise NotImplementedError

    def audit_log(self) -> tuple[AuditEntry, ...]:
        # TODO
        raise NotImplementedError


Subscriber = Callable[[BusMessage], None]


class MessageBus:
    """最小 pub/sub 总线。

    规则：
    - subscribe(topic, handler)：同一 handler 对同一 topic 只登记一次
    - publish(topic, publisher, payload=None)：通知该 topic 全部订阅者；
      并把消息追加到 history（payload 缺省为 {}）
    - history()：按发布时间顺序返回 BusMessage 元组
    - topics()：出现过的 topic（含仅订阅尚未发布的可不计入；
      今日约定：history 里出现过的 + 当前有订阅的，去重保序）
    """

    def __init__(self) -> None:
        # TODO
        raise NotImplementedError

    def subscribe(self, topic: str, handler: Subscriber) -> None:
        # TODO
        raise NotImplementedError

    def publish(
        self,
        topic: str,
        *,
        publisher: str,
        payload: dict[str, Any] | None = None,
    ) -> BusMessage:
        # TODO
        raise NotImplementedError

    def history(self) -> tuple[BusMessage, ...]:
        # TODO
        raise NotImplementedError

    def topics(self) -> tuple[str, ...]:
        # TODO
        raise NotImplementedError


def research_to_board(board: Blackboard, bus: MessageBus) -> tuple[str, ...]:
    """研究员：读 goal，写 findings（至少 2 条），publish research.done。

    findings 规则（确定性）：
    - 第 1 条：f"背景：围绕「{goal}」收集公开要点"
    - 第 2 条：f"候选：列出与「{goal}」相关的 2–3 个对比维度"
    owner=researcher；payload keys=["findings"]
    """
    # TODO
    raise NotImplementedError


def write_to_board(board: Blackboard, bus: MessageBus) -> str:
    """写作者：读 findings，写 draft，publish write.done。

    若 findings 缺失或为空元组 → ValueError（文案含 empty findings）
    draft 格式：
      标题：{goal}
      要点：
      - {finding1}
      - {finding2}
      ...
    owner=writer；payload keys=["draft"]
    """
    # TODO
    raise NotImplementedError


def review_to_board(board: Blackboard, bus: MessageBus) -> dict[str, Any]:
    """审校者：读 draft，写 review dict，publish review.done。

    review 固定键：
      verdict: "approve" | "revise"
      notes: str
      checked_by: "reviewer"
    规则：draft 字符数 >= 40 → approve，否则 revise；
    notes 须包含「黑板」或「draft」字样便于测试。
    若 draft 缺失或非 str → ValueError（含 missing draft）
    owner=reviewer；payload keys=["review"]
    """
    # TODO
    raise NotImplementedError


def run_collaboration(goal: str) -> CollaborationResult:
    """编排：post goal → research → write → review → done。

    trace 约定（成功）：
      orchestrator/post → researcher/research → writer/write
      → reviewer/review → orchestrator/done
    若 goal 规范化失败，由 normalize_goal 抛错（不要吞掉）。
    status 一律 ok（审校 revise 仍算协作完成；rejected 留给扩展）。
    bus_topics 取协作期间 publish 过的 topic 顺序（可含重复则去重保序）。
    """
    # TODO
    raise NotImplementedError


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """`[role] action → detail` 多行文本。"""
    # TODO
    raise NotImplementedError


def summarize_collaboration(result: CollaborationResult) -> dict[str, object]:
    """结构化摘要。

    键：goal / status / findings_count / draft_len / verdict /
        audit_count / bus_topics / trace_actions
    """
    # TODO
    raise NotImplementedError


def build_demo_goals() -> tuple[str, ...]:
    """四条演示目标（测试会按文案/数量断言，建议固定）：

    1. 对比向量数据库选型要点
    2. 整理 Agent 评测指标清单
    3. 总结多智能体通信模式
    4. 梳理 RAG 引用溯源实践
    """
    # TODO
    raise NotImplementedError


def render_blackboard_report(
    results: Sequence[CollaborationResult] | None = None,
) -> str:
    """学习报告（必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题）。"""
    # TODO
    raise NotImplementedError
