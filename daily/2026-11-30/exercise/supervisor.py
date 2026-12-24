"""Day 73 练习：主管-工人模式（Supervisor 路由分派）。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐
- 先写 normalize_task / classify_task
- 再实现四个工人函数
- 最后用 dispatch 串起来并写报告
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

# --- 工人类型 ---

KIND_RESEARCH = "research"
KIND_WRITE = "write"
KIND_CODE = "code"
KIND_OPS = "ops"
KIND_REJECT = "reject"
KIND_ESCALATE = "escalate"

WORKER_KINDS = frozenset({KIND_RESEARCH, KIND_WRITE, KIND_CODE, KIND_OPS})
ROUTE_KINDS = WORKER_KINDS | {KIND_REJECT, KIND_ESCALATE}

# --- 约束 ---

MIN_TASK_LEN = 4
SCORE_GAP_ESCALATE = 0  # 顶级并列且 >=2 类命中 → escalate（见 classify 规则）

REQUIRED_REPORT_SECTIONS = (
    "何为主管-工人模式",
    "路由表",
    "与流水线的差别",
    "今日演示统计",
    "明日预告",
)

# 分类信号词（小写匹配；中文保持原样）
KIND_SIGNALS: dict[str, tuple[str, ...]] = {
    KIND_CODE: ("代码", "实现", "bug", "重构", "函数", "单元测试", "接口实现"),
    KIND_OPS: ("部署", "发布", "重启", "监控", "告警", "回滚", "扩容"),
    KIND_WRITE: ("撰写", "成稿", "润色", "大纲", "博客", "readme", "文案"),
    KIND_RESEARCH: ("调研", "检索", "资料", "对比", "选型", "研究", "搜索"),
}

# 优先级：同分时按此顺序取更「危险/具体」的一侧；但并列强冲突仍 escalate
KIND_PRIORITY: tuple[str, ...] = (KIND_CODE, KIND_OPS, KIND_WRITE, KIND_RESEARCH)


@dataclass(frozen=True)
class Task:
    """用户提交的一条任务。"""

    text: str
    task_id: str = "t1"

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise TypeError("text must be str")
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id must be non-empty str")


@dataclass(frozen=True)
class Classification:
    """分类结果。"""

    kind: str
    scores: dict[str, int]
    reason: str

    def __post_init__(self) -> None:
        if self.kind not in ROUTE_KINDS:
            raise ValueError(f"invalid kind: {self.kind}")
        if not isinstance(self.scores, dict):
            raise TypeError("scores must be dict")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("reason must be non-empty str")


@dataclass(frozen=True)
class WorkResult:
    """工人执行结果。"""

    worker: str
    summary: str
    artifacts: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.worker not in WORKER_KINDS:
            raise ValueError(f"invalid worker: {self.worker}")
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("summary must be non-empty str")
        if not isinstance(self.artifacts, tuple):
            raise TypeError("artifacts must be tuple")


@dataclass(frozen=True)
class TraceEvent:
    """一条可回放事件。"""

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
class DispatchResult:
    """主管调度总结果。"""

    task: Task
    classification: Classification
    status: str  # ok | rejected | escalated
    work: WorkResult | None
    trace: tuple[TraceEvent, ...]

    def __post_init__(self) -> None:
        if self.status not in {"ok", "rejected", "escalated"}:
            raise ValueError(f"invalid status: {self.status}")
        if self.status == "ok" and self.work is None:
            raise ValueError("ok status requires work")
        if self.status != "ok" and self.work is not None:
            raise ValueError("non-ok status must not carry work")
        if not isinstance(self.trace, tuple) or not self.trace:
            raise ValueError("trace must be non-empty tuple")


def normalize_task(text: str) -> str:
    """去掉首尾空白、压缩中间空白。过短则抛 ValueError。"""
    # TODO
    raise NotImplementedError


def score_kinds(text: str) -> dict[str, int]:
    """按 KIND_SIGNALS 统计每类命中次数（子串计数，每词最多 +1）。

    返回四个 worker kind 的分数 dict（即使为 0 也要有键）。
    """
    # TODO
    raise NotImplementedError


def classify_task(text: str) -> Classification:
    """把任务分到唯一路由 kind。

    规则（必须严格遵守）：
    1. normalize_task
    2. score_kinds
    3. 若所有分数为 0 → kind=reject，reason 含「no signal」
    4. 取最高分；若有 ≥2 个 kind 并列最高分且最高分 ≥ 1 → kind=escalate，
       reason 含「tie」
    5. 否则 kind=唯一最高分者，reason 含该 kind 名
    """
    # TODO
    raise NotImplementedError


def worker_research(task: Task) -> WorkResult:
    """调研工人：产出 2 条要点 artifacts，summary 含「调研」。"""
    # TODO
    raise NotImplementedError


def worker_write(task: Task) -> WorkResult:
    """写作工人：产出标题+大纲要点，summary 含「草稿」。"""
    # TODO
    raise NotImplementedError


def worker_code(task: Task) -> WorkResult:
    """代码工人：产出伪代码/步骤，summary 含「实现」。"""
    # TODO
    raise NotImplementedError


def worker_ops(task: Task) -> WorkResult:
    """运维工人：产出检查清单，summary 含「运维」。"""
    # TODO
    raise NotImplementedError


def build_worker_registry() -> dict[str, Callable[[Task], WorkResult]]:
    """返回 kind → worker 可调用对象。"""
    # TODO
    raise NotImplementedError


def dispatch(task: Task | str, *, task_id: str = "t1") -> DispatchResult:
    """主管主流程：分类 →（拒绝|升级|分派执行）。

    trace 约定：
    - 总是先追加 supervisor/classify
    - reject → supervisor/reject，status=rejected，work=None
    - escalate → supervisor/escalate，status=escalated，work=None
    - 成功 → supervisor/assign → {worker}/work → supervisor/done，status=ok
    """
    # TODO
    raise NotImplementedError


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """`[role] action → detail` 多行文本。"""
    # TODO
    raise NotImplementedError


def summarize_dispatch(result: DispatchResult) -> dict[str, object]:
    """结构化摘要。

    键：task_id / task / kind / status / worker / artifact_count / trace_actions
    """
    # TODO
    raise NotImplementedError


def build_demo_tasks() -> tuple[Task, ...]:
    """六条演示任务（测试会按文案断言，建议固定顺序）：

    1. 调研向量数据库选型资料          → research
    2. 撰写一篇 Agent 入门博客大纲      → write
    3. 修复登录接口的 bug 并补单元测试  → code
    4. 生产环境告警后准备回滚发布        → ops
    5. 今天天气怎么样                    → reject
    6. 调研后撰写并部署上线一整套        → escalate（多类并列/多信号冲突）
    """
    # TODO
    raise NotImplementedError


def render_supervisor_report(results: Sequence[DispatchResult] | None = None) -> str:
    """学习报告（必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题）。"""
    # TODO
    raise NotImplementedError
