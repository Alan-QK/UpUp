"""Day 73 参考实现：主管-工人模式（Supervisor 路由分派）。

全程只用标准库——不调用 LLM。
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

REQUIRED_REPORT_SECTIONS = (
    "何为主管-工人模式",
    "路由表",
    "与流水线的差别",
    "今日演示统计",
    "明日预告",
)

KIND_SIGNALS: dict[str, tuple[str, ...]] = {
    KIND_CODE: ("代码", "实现", "bug", "重构", "函数", "单元测试", "接口实现"),
    KIND_OPS: ("部署", "发布", "重启", "监控", "告警", "回滚", "扩容"),
    KIND_WRITE: ("撰写", "成稿", "润色", "大纲", "博客", "readme", "文案"),
    KIND_RESEARCH: ("调研", "检索", "资料", "对比", "选型", "研究", "搜索"),
}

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
    status: str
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
    if not isinstance(text, str):
        raise TypeError("task text must be str")
    cleaned = " ".join(text.split())
    if len(cleaned) < MIN_TASK_LEN:
        raise ValueError(f"task too short (min {MIN_TASK_LEN})")
    return cleaned


def score_kinds(text: str) -> dict[str, int]:
    """按 KIND_SIGNALS 统计每类命中次数（每词最多 +1）。"""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    lowered = text.lower()
    scores: dict[str, int] = {kind: 0 for kind in KIND_PRIORITY}
    for kind, signals in KIND_SIGNALS.items():
        hit = 0
        for signal in signals:
            needle = signal.lower()
            if needle and needle in lowered:
                hit += 1
        scores[kind] = hit
    return scores


def classify_task(text: str) -> Classification:
    """把任务分到唯一路由 kind。"""
    normalized = normalize_task(text)
    scores = score_kinds(normalized)
    positive = {k: v for k, v in scores.items() if v > 0}
    if not positive:
        return Classification(
            kind=KIND_REJECT,
            scores=scores,
            reason="no signal matched any worker",
        )

    top = max(positive.values())
    leaders = sorted(k for k, v in positive.items() if v == top)
    if len(leaders) >= 2:
        return Classification(
            kind=KIND_ESCALATE,
            scores=scores,
            reason=f"tie between {','.join(leaders)} at score={top}",
        )

    winner = leaders[0]
    return Classification(
        kind=winner,
        scores=scores,
        reason=f"selected {winner} with score={top}",
    )


def worker_research(task: Task) -> WorkResult:
    """调研工人。"""
    topic = task.text
    return WorkResult(
        worker=KIND_RESEARCH,
        summary=f"调研完成：已整理「{topic}」的要点",
        artifacts=(
            f"背景：围绕「{topic}」收集公开资料",
            "结论候选：列出 2–3 个可选方案待对比",
        ),
    )


def worker_write(task: Task) -> WorkResult:
    """写作工人。"""
    return WorkResult(
        worker=KIND_WRITE,
        summary=f"草稿完成：已为「{task.text}」生成提纲",
        artifacts=(
            f"标题候选：{task.text[:24]}",
            "大纲：引言 → 要点 → 小结",
        ),
    )


def worker_code(task: Task) -> WorkResult:
    """代码工人。"""
    return WorkResult(
        worker=KIND_CODE,
        summary=f"实现草案：针对「{task.text}」给出步骤",
        artifacts=(
            "步骤：复现 → 定位 → 修补 → 补测",
            "伪代码：def fix(): reproduce(); patch(); test()",
        ),
    )


def worker_ops(task: Task) -> WorkResult:
    """运维工人。"""
    return WorkResult(
        worker=KIND_OPS,
        summary=f"运维清单：针对「{task.text}」准备检查项",
        artifacts=(
            "检查：监控是否恢复 / 错误率 / 延迟",
            "动作：确认版本 → 回滚或热修 → 复盘",
        ),
    )


def build_worker_registry() -> dict[str, Callable[[Task], WorkResult]]:
    """返回 kind → worker。"""
    return {
        KIND_RESEARCH: worker_research,
        KIND_WRITE: worker_write,
        KIND_CODE: worker_code,
        KIND_OPS: worker_ops,
    }


def dispatch(task: Task | str, *, task_id: str = "t1") -> DispatchResult:
    """主管主流程：分类 →（拒绝|升级|分派执行）。"""
    if isinstance(task, Task):
        normalized = normalize_task(task.text)
        current = Task(text=normalized, task_id=task.task_id)
    else:
        current = Task(text=normalize_task(task), task_id=task_id)

    classification = classify_task(current.text)
    events: list[TraceEvent] = [
        TraceEvent(
            role="supervisor",
            action="classify",
            detail=f"kind={classification.kind} {classification.reason}",
        )
    ]

    if classification.kind == KIND_REJECT:
        events.append(
            TraceEvent(
                role="supervisor",
                action="reject",
                detail=classification.reason,
            )
        )
        return DispatchResult(
            task=current,
            classification=classification,
            status="rejected",
            work=None,
            trace=tuple(events),
        )

    if classification.kind == KIND_ESCALATE:
        events.append(
            TraceEvent(
                role="supervisor",
                action="escalate",
                detail="needs_human",
            )
        )
        return DispatchResult(
            task=current,
            classification=classification,
            status="escalated",
            work=None,
            trace=tuple(events),
        )

    registry = build_worker_registry()
    worker_fn = registry[classification.kind]
    events.append(
        TraceEvent(
            role="supervisor",
            action="assign",
            detail=f"worker={classification.kind}",
        )
    )
    work = worker_fn(current)
    events.append(
        TraceEvent(
            role=classification.kind,
            action="work",
            detail=f"artifacts={len(work.artifacts)}",
        )
    )
    events.append(
        TraceEvent(
            role="supervisor",
            action="done",
            detail="ok",
        )
    )
    return DispatchResult(
        task=current,
        classification=classification,
        status="ok",
        work=work,
        trace=tuple(events),
    )


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 打成多行文本。"""
    return "\n".join(f"[{ev.role}] {ev.action} → {ev.detail}" for ev in trace)


def summarize_dispatch(result: DispatchResult) -> dict[str, object]:
    """结构化摘要。"""
    if not isinstance(result, DispatchResult):
        raise TypeError("result must be DispatchResult")
    return {
        "task_id": result.task.task_id,
        "task": result.task.text,
        "kind": result.classification.kind,
        "status": result.status,
        "worker": None if result.work is None else result.work.worker,
        "artifact_count": 0 if result.work is None else len(result.work.artifacts),
        "trace_actions": [ev.action for ev in result.trace],
    }


def build_demo_tasks() -> tuple[Task, ...]:
    """六条演示任务。"""
    return (
        Task(text="调研向量数据库选型资料", task_id="d1"),
        Task(text="撰写一篇 Agent 入门博客大纲", task_id="d2"),
        Task(text="修复登录接口的 bug 并补单元测试", task_id="d3"),
        Task(text="生产环境告警后准备回滚发布", task_id="d4"),
        Task(text="今天天气怎么样", task_id="d5"),
        Task(text="调研后撰写并部署上线一整套", task_id="d6"),
    )


def render_supervisor_report(results: Sequence[DispatchResult] | None = None) -> str:
    """学习报告（含规定二级标题）。"""
    if results is None:
        items = [dispatch(t) for t in build_demo_tasks()]
    else:
        items = list(results)
    if not items:
        raise ValueError("results must be non-empty")

    ok_n = sum(1 for r in items if r.status == "ok")
    rej_n = sum(1 for r in items if r.status == "rejected")
    esc_n = sum(1 for r in items if r.status == "escalated")

    lines: list[str] = [
        "# Day 73 学习报告｜主管-工人模式",
        "",
        "## 何为主管-工人模式",
        "Supervisor 按任务类型把请求路由到专职工人；每次通常只打一个工人。",
        "调度者负责分类与分派，不替代工人产出正文。",
        "",
        "## 路由表",
        "关键词打分 → 唯一 winner；全零 reject；并列最高分 escalate。",
        "路由表是可测合约，不是模型黑盒随便挑。",
        "",
        "## 与流水线的差别",
        "流水线是固定串行交接（A→B）；主管-工人是异构请求分流（1→N 选 1）。",
        "分不清就拒绝或升级，不要硬塞。",
        "",
        "## 今日演示统计",
        f"- 任务数：{len(items)}（ok={ok_n}, rejected={rej_n}, escalated={esc_n}）",
        "",
    ]
    for result in items:
        sm = summarize_dispatch(result)
        lines.append(
            f"- {sm['task_id']}: kind={sm['kind']} status={sm['status']} "
            f"actions={sm['trace_actions']}"
        )

    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 74 将学习共享黑板 / 消息总线：多角色读写同一份共享状态。",
            "",
        ]
    )

    report = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        heading = f"## {section}"
        if heading not in report:
            raise RuntimeError(f"missing report section: {section}")
    return report
