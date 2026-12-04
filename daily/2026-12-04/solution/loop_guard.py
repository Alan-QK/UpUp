"""参考实现：请先自己完成 exercise/ 再对照。

Day 77 · 循环与冲突检测
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

# --- 违规类型 / 会话状态 ---

VIOLATION_EXACT_REPEAT = "exact_repeat"
VIOLATION_FREQUENCY = "frequency"
VIOLATION_PING_PONG = "ping_pong"
VIOLATION_WRITE_CONFLICT = "write_conflict"
VALID_VIOLATIONS = frozenset(
    {
        VIOLATION_EXACT_REPEAT,
        VIOLATION_FREQUENCY,
        VIOLATION_PING_PONG,
        VIOLATION_WRITE_CONFLICT,
    }
)

STATUS_OK = "ok"
STATUS_ABORTED = "aborted"

DEFAULT_MAX_CONSECUTIVE = 2
DEFAULT_WINDOW_SIZE = 6
DEFAULT_MAX_SAME_IN_WINDOW = 3
DEFAULT_PING_PONG_MIN_TURNS = 4

REQUIRED_REPORT_SECTIONS = (
    "何为循环与冲突检测",
    "与 Day47 步数上限的差别",
    "四类防护规则",
    "今日演示统计",
    "明日预告",
)


@dataclass(frozen=True)
class ToolCall:
    """一次工具调用（用于循环检测）。"""

    agent: str
    tool: str
    args: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.agent, str) or not self.agent.strip():
            raise ValueError("agent must be non-empty str")
        if not isinstance(self.tool, str) or not self.tool.strip():
            raise ValueError("tool must be non-empty str")
        if not isinstance(self.args, tuple):
            raise TypeError("args must be tuple of (key, value) pairs")
        for item in self.args:
            if (
                not isinstance(item, tuple)
                or len(item) != 2
                or not isinstance(item[0], str)
                or not isinstance(item[1], str)
            ):
                raise TypeError("each arg must be (str, str)")

    @classmethod
    def from_mapping(cls, agent: str, tool: str, args: Mapping[str, str] | None = None) -> ToolCall:
        """用 dict 构造，参数按 key 排序以保证指纹稳定。"""
        raw = args or {}
        if not isinstance(raw, Mapping):
            raise TypeError("args must be a mapping")
        pairs = tuple(sorted((str(k), str(v)) for k, v in raw.items()))
        return cls(agent=agent, tool=tool, args=pairs)

    @property
    def fingerprint(self) -> str:
        """循环检测指纹：tool + 规范化参数（不含 agent）。"""
        if not self.args:
            return self.tool
        payload = ",".join(f"{k}={v}" for k, v in self.args)
        return f"{self.tool}|{payload}"

    @property
    def actor_action(self) -> str:
        """乒乓检测：agent + tool（不含参数细节）。"""
        return f"{self.agent}:{self.tool}"


@dataclass(frozen=True)
class WriteOp:
    """一次黑板写入（用于冲突检测）。"""

    agent: str
    key: str
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.agent, str) or not self.agent.strip():
            raise ValueError("agent must be non-empty str")
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("key must be non-empty str")
        if not isinstance(self.value, str):
            raise TypeError("value must be str")


@dataclass(frozen=True)
class Violation:
    """一次防护触发。"""

    kind: str
    detail: str
    step_index: int

    def __post_init__(self) -> None:
        if self.kind not in VALID_VIOLATIONS:
            raise ValueError(f"invalid violation kind: {self.kind}")
        if not isinstance(self.detail, str):
            raise TypeError("detail must be str")
        if not isinstance(self.step_index, int) or self.step_index < 0:
            raise ValueError("step_index must be int >= 0")


@dataclass(frozen=True)
class TraceEvent:
    """会话一步痕迹。"""

    action: str
    detail: str = ""


@dataclass(frozen=True)
class GuardConfig:
    """防护配置。"""

    max_consecutive_identical: int = DEFAULT_MAX_CONSECUTIVE
    window_size: int = DEFAULT_WINDOW_SIZE
    max_same_in_window: int = DEFAULT_MAX_SAME_IN_WINDOW
    detect_ping_pong: bool = True
    ping_pong_min_turns: int = DEFAULT_PING_PONG_MIN_TURNS

    def __post_init__(self) -> None:
        if self.max_consecutive_identical < 2:
            raise ValueError("max_consecutive_identical must be >= 2")
        if self.window_size < 2:
            raise ValueError("window_size must be >= 2")
        if self.max_same_in_window < 2:
            raise ValueError("max_same_in_window must be >= 2")
        if self.ping_pong_min_turns < 4 or self.ping_pong_min_turns % 2 != 0:
            raise ValueError("ping_pong_min_turns must be even and >= 4")
        if not isinstance(self.detect_ping_pong, bool):
            raise TypeError("detect_ping_pong must be bool")


@dataclass
class GuardState:
    """运行时状态：工具历史 + 黑板所有权。"""

    tool_history: list[ToolCall] = field(default_factory=list)
    blackboard: dict[str, tuple[str, str]] = field(default_factory=dict)
    # key -> (owner_agent, value)


@dataclass(frozen=True)
class SessionResult:
    """一次受防护会话的结果。"""

    status: str
    steps_applied: int
    violations: tuple[Violation, ...]
    trace: tuple[TraceEvent, ...]
    final_blackboard: dict[str, tuple[str, str]]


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


def check_exact_repeat(
    history: Sequence[ToolCall],
    call: ToolCall,
    *,
    max_consecutive: int,
    step_index: int,
) -> Violation | None:
    """连续相同指纹达到阈值 → exact_repeat。

    例如 max_consecutive=2：历史末尾已有 1 个相同指纹，本次再来 → 连续 2 次触发。
    """
    if max_consecutive < 2:
        raise ValueError("max_consecutive must be >= 2")
    streak = 1
    for prev in reversed(history):
        if prev.fingerprint == call.fingerprint:
            streak += 1
            if streak >= max_consecutive:
                return Violation(
                    kind=VIOLATION_EXACT_REPEAT,
                    detail=f"fingerprint={call.fingerprint} streak={streak}",
                    step_index=step_index,
                )
        else:
            break
    return None


def check_frequency(
    history: Sequence[ToolCall],
    call: ToolCall,
    *,
    window_size: int,
    max_same: int,
    step_index: int,
) -> Violation | None:
    """滑动窗口内相同指纹出现次数（含本次）达到阈值 → frequency。"""
    if window_size < 2 or max_same < 2:
        raise ValueError("window_size and max_same must be >= 2")
    window = list(history[-(window_size - 1) :]) if window_size > 1 else []
    count = 1 + sum(1 for c in window if c.fingerprint == call.fingerprint)
    if count >= max_same:
        return Violation(
            kind=VIOLATION_FREQUENCY,
            detail=f"fingerprint={call.fingerprint} count={count}/{window_size}",
            step_index=step_index,
        )
    return None


def check_ping_pong(
    history: Sequence[ToolCall],
    call: ToolCall,
    *,
    min_turns: int,
    step_index: int,
) -> Violation | None:
    """检测末尾是否形成 A-B-A-B… 的 actor_action 乒乓。

    规则：取含本次在内的最近 min_turns 步；
    - 恰好 2 个不同的 actor_action
    - 偶数下标同一种，奇数下标另一种
    - 相邻步必须不同（真正交替）
    """
    if min_turns < 4 or min_turns % 2 != 0:
        raise ValueError("min_turns must be even and >= 4")
    seq = [c.actor_action for c in history] + [call.actor_action]
    if len(seq) < min_turns:
        return None
    tail = seq[-min_turns:]
    a, b = tail[0], tail[1]
    if a == b:
        return None
    kinds = {a, b}
    if len(kinds) != 2:
        return None
    for i, item in enumerate(tail):
        expected = a if i % 2 == 0 else b
        if item != expected:
            return None
    # 确认整段只有这两种且严格交替（上面已保证）
    return Violation(
        kind=VIOLATION_PING_PONG,
        detail=f"pattern={a}<->{b} turns={min_turns}",
        step_index=step_index,
    )


def check_write_conflict(
    state: GuardState,
    op: WriteOp,
    *,
    step_index: int,
) -> Violation | None:
    """其他 agent 已写过同一 key，且 value 不同 → write_conflict。

    同 agent 覆盖、或同值幂等写入：允许。
    """
    existing = state.blackboard.get(op.key)
    if existing is None:
        return None
    owner, value = existing
    if owner != op.agent and value != op.value:
        return Violation(
            kind=VIOLATION_WRITE_CONFLICT,
            detail=f"key={op.key} owner={owner} value={preview(value, 24)} vs {op.agent}:{preview(op.value, 24)}",
            step_index=step_index,
        )
    return None


def evaluate_tool_call(
    state: GuardState,
    call: ToolCall,
    config: GuardConfig,
    *,
    step_index: int,
) -> Violation | None:
    """按优先级检查工具调用：exact_repeat → frequency → ping_pong。"""
    hit = check_exact_repeat(
        state.tool_history,
        call,
        max_consecutive=config.max_consecutive_identical,
        step_index=step_index,
    )
    if hit:
        return hit
    hit = check_frequency(
        state.tool_history,
        call,
        window_size=config.window_size,
        max_same=config.max_same_in_window,
        step_index=step_index,
    )
    if hit:
        return hit
    if config.detect_ping_pong:
        hit = check_ping_pong(
            state.tool_history,
            call,
            min_turns=config.ping_pong_min_turns,
            step_index=step_index,
        )
        if hit:
            return hit
    return None


def apply_tool_call(
    state: GuardState,
    call: ToolCall,
    config: GuardConfig,
    *,
    step_index: int,
) -> Violation | None:
    """检查通过后写入 tool_history；违规则不写入。"""
    violation = evaluate_tool_call(state, call, config, step_index=step_index)
    if violation is not None:
        return violation
    state.tool_history.append(call)
    return None


def apply_write(
    state: GuardState,
    op: WriteOp,
    *,
    step_index: int,
) -> Violation | None:
    """检查写冲突；通过则更新黑板。"""
    violation = check_write_conflict(state, op, step_index=step_index)
    if violation is not None:
        return violation
    state.blackboard[op.key] = (op.agent, op.value)
    return None


def run_guarded_session(
    steps: Sequence[ToolCall | WriteOp],
    *,
    config: GuardConfig | None = None,
) -> SessionResult:
    """逐步执行；任一防护触发 → aborted，后续步骤不执行。"""
    config = config or GuardConfig()
    state = GuardState()
    trace: list[TraceEvent] = [TraceEvent("start", f"steps={len(steps)}")]
    violations: list[Violation] = []
    applied = 0

    for idx, step in enumerate(steps):
        if isinstance(step, ToolCall):
            trace.append(
                TraceEvent(
                    "tool_call",
                    f"{step.agent}.{step.tool} fp={step.fingerprint}",
                )
            )
            violation = apply_tool_call(state, step, config, step_index=idx)
            if violation is not None:
                violations.append(violation)
                trace.append(TraceEvent("guard_trip", f"{violation.kind}:{violation.detail}"))
                trace.append(TraceEvent("abort", STATUS_ABORTED))
                return SessionResult(
                    status=STATUS_ABORTED,
                    steps_applied=applied,
                    violations=tuple(violations),
                    trace=tuple(trace),
                    final_blackboard=dict(state.blackboard),
                )
            trace.append(TraceEvent("tool_ok", step.fingerprint))
        elif isinstance(step, WriteOp):
            trace.append(
                TraceEvent(
                    "write",
                    f"{step.agent}->{step.key}={preview(step.value, 24)}",
                )
            )
            violation = apply_write(state, step, step_index=idx)
            if violation is not None:
                violations.append(violation)
                trace.append(TraceEvent("guard_trip", f"{violation.kind}:{violation.detail}"))
                trace.append(TraceEvent("abort", STATUS_ABORTED))
                return SessionResult(
                    status=STATUS_ABORTED,
                    steps_applied=applied,
                    violations=tuple(violations),
                    trace=tuple(trace),
                    final_blackboard=dict(state.blackboard),
                )
            trace.append(TraceEvent("write_ok", step.key))
        else:
            raise TypeError(f"unsupported step type: {type(step)!r}")
        applied += 1

    trace.append(TraceEvent("done", STATUS_OK))
    return SessionResult(
        status=STATUS_OK,
        steps_applied=applied,
        violations=tuple(violations),
        trace=tuple(trace),
        final_blackboard=dict(state.blackboard),
    )


def render_trace(trace: Sequence[TraceEvent]) -> str:
    """把 trace 渲成可读文本。"""
    lines: list[str] = []
    for i, ev in enumerate(trace, start=1):
        extra = f" · {ev.detail}" if ev.detail else ""
        lines.append(f"{i}. {ev.action}{extra}")
    return "\n".join(lines)


def summarize_result(result: SessionResult) -> dict[str, Any]:
    """结构化摘要。"""
    first = result.violations[0] if result.violations else None
    return {
        "status": result.status,
        "steps_applied": result.steps_applied,
        "violation_kind": first.kind if first else "",
        "violation_detail": first.detail if first else "",
        "trace_actions": [e.action for e in result.trace],
        "board_keys": sorted(result.final_blackboard.keys()),
    }


def build_demo_cases() -> dict[str, tuple[ToolCall | WriteOp, ...]]:
    """五条演示：happy / exact_repeat / frequency / ping_pong / write_conflict。"""
    search = lambda agent, q: ToolCall.from_mapping(agent, "search", {"q": q})
    draft = lambda agent: ToolCall.from_mapping(agent, "draft", {"section": "intro"})
    calc = lambda agent, expr: ToolCall.from_mapping(agent, "calc", {"expr": expr})

    happy: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "agent loop"),
        WriteOp("researcher", "findings", "loop guard basics"),
        draft("writer"),
        WriteOp("writer", "article", "draft v1"),
        calc("researcher", "1+1"),
    )
    exact: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "same"),
        search("researcher", "same"),  # consecutive identical → trip at step 1
    )
    # 窗口内第 3 次相同指纹触发（中间插入噪音，避免 exact_repeat）
    freq: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "hot"),
        calc("researcher", "2+2"),
        search("researcher", "hot"),
        draft("writer"),
        search("researcher", "hot"),  # 第 3 次
    )
    ping: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "a"),
        draft("writer"),
        search("researcher", "b"),
        draft("writer"),  # A-B-A-B → ping_pong
    )
    conflict: tuple[ToolCall | WriteOp, ...] = (
        WriteOp("researcher", "draft", "version-from-research"),
        WriteOp("writer", "draft", "version-from-writer"),  # conflict
    )
    return {
        "happy": happy,
        "exact_repeat": exact,
        "frequency": freq,
        "ping_pong": ping,
        "write_conflict": conflict,
    }


def run_demo_suite(*, config: GuardConfig | None = None) -> dict[str, SessionResult]:
    """跑全部演示用例。"""
    config = config or GuardConfig()
    return {
        name: run_guarded_session(steps, config=config)
        for name, steps in build_demo_cases().items()
    }


def render_loop_report(results: Mapping[str, SessionResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题。"""
    results = dict(results) if results is not None else run_demo_suite()
    lines = [
        "# Day 77 学习报告｜循环与冲突检测",
        "",
        "## 何为循环与冲突检测",
        "在多智能体 / Agent Loop 运行时拦截无意义重复工具调用、乒乓拉扯与黑板写冲突，避免空转烧钱。",
        "",
        "## 与 Day47 步数上限的差别",
        "Day47 的 max_steps 是「跑够步数就停」的硬顶；Day77 是「发现病态模式立刻停」的内容敏感护栏。两层应并存。",
        "",
        "## 四类防护规则",
        f"- exact_repeat：连续相同指纹达到 {DEFAULT_MAX_CONSECUTIVE}",
        f"- frequency：窗口 {DEFAULT_WINDOW_SIZE} 内相同指纹达到 {DEFAULT_MAX_SAME_IN_WINDOW}",
        f"- ping_pong：actor_action 严格交替达到 {DEFAULT_PING_PONG_MIN_TURNS} 步",
        "- write_conflict：不同 agent 对同一 key 写入不同 value",
        "",
        "## 今日演示统计",
    ]
    for name, result in results.items():
        sm = summarize_result(result)
        kind = sm["violation_kind"] or "-"
        lines.append(
            f"- {name} → {sm['status']} (applied={sm['steps_applied']}, violation={kind})"
        )
    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 78｜多智能体成本控制：全局 step / token 预算，防止协作放大账单。",
            "",
        ]
    )
    text = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in text:
            raise RuntimeError(f"missing report section: {section}")
    return text
