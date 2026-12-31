"""Day 77 练习：循环与冲突检测。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐
- 先实现四个 check_* 与 evaluate_tool_call
- 再实现 apply_* 与 run_guarded_session
- 最后补 demo 套件与报告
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

    TODO:
    - 从 history 末尾往前数，连续 fingerprint == call.fingerprint 的 streak
    - streak 从 1 起算（含本次 call）
    - streak >= max_consecutive → 返回 Violation(EXACT_REPEAT, ...)
    - 否则 None
    """
    raise NotImplementedError


def check_frequency(
    history: Sequence[ToolCall],
    call: ToolCall,
    *,
    window_size: int,
    max_same: int,
    step_index: int,
) -> Violation | None:
    """滑动窗口内相同指纹出现次数（含本次）达到阈值 → frequency。

    TODO:
    - 取 history 的最近 (window_size - 1) 条，加上本次 call
    - 统计 fingerprint 相同次数
    - count >= max_same → Violation(FREQUENCY, ...)
    """
    raise NotImplementedError


def check_ping_pong(
    history: Sequence[ToolCall],
    call: ToolCall,
    *,
    min_turns: int,
    step_index: int,
) -> Violation | None:
    """检测末尾是否形成 A-B-A-B… 的 actor_action 乒乓。

    TODO:
    - 拼出含本次的 actor_action 序列；长度 < min_turns → None
    - 取末尾 min_turns；a=tail[0], b=tail[1]；a==b → None
    - 偶数下标全是 a，奇数下标全是 b → Violation(PING_PONG, ...)
    - 否则 None
    """
    raise NotImplementedError


def check_write_conflict(
    state: GuardState,
    op: WriteOp,
    *,
    step_index: int,
) -> Violation | None:
    """其他 agent 已写过同一 key，且 value 不同 → write_conflict。

    TODO:
    - key 不存在 → None
    - 同 agent 覆盖 → None
    - 不同 agent 但 value 相同（幂等）→ None
    - 不同 agent 且 value 不同 → Violation(WRITE_CONFLICT, ...)
    """
    raise NotImplementedError


def evaluate_tool_call(
    state: GuardState,
    call: ToolCall,
    config: GuardConfig,
    *,
    step_index: int,
) -> Violation | None:
    """按优先级检查工具调用：exact_repeat → frequency → ping_pong。

    TODO: 依次调用三个 check_*；detect_ping_pong=False 时跳过乒乓。
    """
    raise NotImplementedError


def apply_tool_call(
    state: GuardState,
    call: ToolCall,
    config: GuardConfig,
    *,
    step_index: int,
) -> Violation | None:
    """检查通过后写入 tool_history；违规则不写入。

    TODO:
    - evaluate_tool_call；有违规直接返回，不改 history
    - 否则 append 到 tool_history，返回 None
    """
    raise NotImplementedError


def apply_write(
    state: GuardState,
    op: WriteOp,
    *,
    step_index: int,
) -> Violation | None:
    """检查写冲突；通过则更新黑板。

    TODO:
    - check_write_conflict；有违规直接返回
    - 否则 blackboard[key] = (agent, value)
    """
    raise NotImplementedError


def run_guarded_session(
    steps: Sequence[ToolCall | WriteOp],
    *,
    config: GuardConfig | None = None,
) -> SessionResult:
    """逐步执行；任一防护触发 → aborted，后续步骤不执行。

    TODO 流程（trace 动作名必须对齐测试）:
    1. start
    2. ToolCall → tool_call →（违规：guard_trip → abort）或 tool_ok
    3. WriteOp → write →（违规：guard_trip → abort）或 write_ok
    4. 全部成功 → done(ok)
    5. steps_applied = 成功落地的步数（违规那一步不算）
    """
    raise NotImplementedError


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
        search("researcher", "same"),
    )
    freq: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "hot"),
        calc("researcher", "2+2"),
        search("researcher", "hot"),
        draft("writer"),
        search("researcher", "hot"),
    )
    ping: tuple[ToolCall | WriteOp, ...] = (
        search("researcher", "a"),
        draft("writer"),
        search("researcher", "b"),
        draft("writer"),
    )
    conflict: tuple[ToolCall | WriteOp, ...] = (
        WriteOp("researcher", "draft", "version-from-research"),
        WriteOp("writer", "draft", "version-from-writer"),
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
    # TODO: 默认 config，逐个 case 跑 run_guarded_session
    raise NotImplementedError


def render_loop_report(results: Mapping[str, SessionResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题。"""
    # TODO: 生成 markdown；统计每条结果；明日预告写 Day 78
    raise NotImplementedError
