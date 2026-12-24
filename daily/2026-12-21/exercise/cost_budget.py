"""Day 78 练习：多智能体成本控制。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐
- 先实现 estimate_* / would_exceed / charge
- 再实现 run_budgeted_session
- 最后补 demo 套件与报告
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

# --- 限额原因 / 会话状态 ---

REASON_STEPS = "steps"
REASON_TOKENS = "tokens"
REASON_COST = "cost"
VALID_REASONS = frozenset({REASON_STEPS, REASON_TOKENS, REASON_COST})

STATUS_OK = "ok"
STATUS_BUDGET_EXCEEDED = "budget_exceeded"

DEFAULT_MAX_STEPS = 8
DEFAULT_MAX_TOKENS = 6000
DEFAULT_MAX_COST_USD = 0.02
DEFAULT_INPUT_PER_1K = 0.002
DEFAULT_OUTPUT_PER_1K = 0.006

REQUIRED_REPORT_SECTIONS = (
    "何为多智能体成本控制",
    "与步数上限/循环护栏的差别",
    "三层预算规则",
    "今日演示统计",
    "明日预告",
)


@dataclass(frozen=True)
class LlmCharge:
    """一次 LLM 调用入账请求：占 1 step + token + 费用。"""

    agent: str
    input_tokens: int
    output_tokens: int

    def __post_init__(self) -> None:
        if not isinstance(self.agent, str) or not self.agent.strip():
            raise ValueError("agent must be non-empty str")
        if not isinstance(self.input_tokens, int) or self.input_tokens < 0:
            raise ValueError("input_tokens must be int >= 0")
        if not isinstance(self.output_tokens, int) or self.output_tokens < 0:
            raise ValueError("output_tokens must be int >= 0")


@dataclass(frozen=True)
class ToolCharge:
    """一次工具调用入账请求：占 1 step，不计 token/费用。"""

    agent: str
    tool: str

    def __post_init__(self) -> None:
        if not isinstance(self.agent, str) or not self.agent.strip():
            raise ValueError("agent must be non-empty str")
        if not isinstance(self.tool, str) or not self.tool.strip():
            raise ValueError("tool must be non-empty str")


ChargeEvent = LlmCharge | ToolCharge


@dataclass(frozen=True)
class BudgetConfig:
    """全局预算配置。"""

    max_steps: int = DEFAULT_MAX_STEPS
    max_tokens: int = DEFAULT_MAX_TOKENS
    max_cost_usd: float = DEFAULT_MAX_COST_USD
    input_per_1k: float = DEFAULT_INPUT_PER_1K
    output_per_1k: float = DEFAULT_OUTPUT_PER_1K

    def __post_init__(self) -> None:
        if self.max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be >= 1")
        if self.max_cost_usd <= 0:
            raise ValueError("max_cost_usd must be > 0")
        if self.input_per_1k < 0 or self.output_per_1k < 0:
            raise ValueError("rates must be >= 0")


@dataclass(frozen=True)
class BudgetViolation:
    """一次预算触发。"""

    reason: str
    detail: str
    step_index: int

    def __post_init__(self) -> None:
        if self.reason not in VALID_REASONS:
            raise ValueError(f"invalid reason: {self.reason}")
        if not isinstance(self.detail, str):
            raise TypeError("detail must be str")
        if not isinstance(self.step_index, int) or self.step_index < 0:
            raise ValueError("step_index must be int >= 0")


@dataclass(frozen=True)
class TraceEvent:
    """会话一步痕迹。"""

    action: str
    detail: str = ""


@dataclass
class AgentUsage:
    """单个 agent 的累计用量。"""

    steps: int = 0
    tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class BudgetLedger:
    """全局账本。"""

    steps_used: int = 0
    tokens_used: int = 0
    cost_usd: float = 0.0
    per_agent: dict[str, AgentUsage] = field(default_factory=dict)


@dataclass(frozen=True)
class SessionResult:
    """一次受预算约束会话的结果。"""

    status: str
    steps_charged: int
    tokens_charged: int
    cost_usd: float
    violations: tuple[BudgetViolation, ...]
    trace: tuple[TraceEvent, ...]
    per_agent: dict[str, AgentUsage]


def usd_to_micros(amount: float) -> int:
    """美元 → 微美元（×1e6 四舍五入），避免裸浮点比较。"""
    if not isinstance(amount, (int, float)):
        raise TypeError("amount must be number")
    return int(round(float(amount) * 1_000_000))


def micros_to_usd(micros: int) -> float:
    """微美元 → 美元。"""
    if not isinstance(micros, int):
        raise TypeError("micros must be int")
    return micros / 1_000_000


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


def estimate_llm_tokens(event: LlmCharge) -> int:
    """LLM 事件占用的 token 总数。"""
    return event.input_tokens + event.output_tokens


def estimate_llm_cost_usd(event: LlmCharge, config: BudgetConfig) -> float:
    """按千 token 单价估算费用（美元）。

    TODO:
    - cost = input_tokens/1000 * input_per_1k + output_tokens/1000 * output_per_1k
    - 返回 float（比较时用 usd_to_micros）
    """
    raise NotImplementedError


def estimate_event(
    event: ChargeEvent, config: BudgetConfig
) -> tuple[int, int, float]:
    """返回 (steps_delta, tokens_delta, cost_usd_delta)。

    TODO:
    - LlmCharge → (1, tokens, cost)
    - ToolCharge → (1, 0, 0.0)
    """
    raise NotImplementedError


def would_exceed(
    ledger: BudgetLedger,
    event: ChargeEvent,
    config: BudgetConfig,
    *,
    step_index: int,
) -> BudgetViolation | None:
    """若入账会超限，返回对应 Violation；否则 None。

    TODO 优先级（固定顺序，只报第一个）:
    1. steps: steps_used + delta > max_steps → REASON_STEPS
    2. tokens: tokens_used + delta > max_tokens → REASON_TOKENS
    3. cost: 用微美元比较 cost_usd + delta > max_cost_usd → REASON_COST
    """
    raise NotImplementedError


def charge(
    ledger: BudgetLedger,
    event: ChargeEvent,
    config: BudgetConfig,
    *,
    step_index: int,
) -> BudgetViolation | None:
    """先 would_exceed；通过则写入全局与 per_agent；违规则账本不变。

    TODO:
    - 违规直接返回 Violation，不改 ledger
    - 通过：更新 steps/tokens/cost，以及 per_agent[agent]
    """
    raise NotImplementedError


def run_budgeted_session(
    events: Sequence[ChargeEvent],
    *,
    config: BudgetConfig | None = None,
) -> SessionResult:
    """逐步入账；任一预算触发 → budget_exceeded，后续不执行。

    TODO 流程（trace 动作名必须对齐测试）:
    1. start
    2. LlmCharge → charge_llm →（违规：budget_trip → abort）或 llm_ok
    3. ToolCharge → charge_tool →（违规：budget_trip → abort）或 tool_ok
    4. 全部成功 → done(ok)
    5. steps_charged / tokens_charged / cost_usd 只统计成功入账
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
        "steps_charged": result.steps_charged,
        "tokens_charged": result.tokens_charged,
        "cost_usd": result.cost_usd,
        "violation_reason": first.reason if first else "",
        "violation_detail": first.detail if first else "",
        "trace_actions": [e.action for e in result.trace],
        "agents": sorted(result.per_agent.keys()),
    }


def build_demo_cases() -> dict[str, tuple[ChargeEvent, ...]]:
    """五条演示：happy / step_limit / token_limit / cost_limit / amplify。"""
    llm = lambda agent, inp, out: LlmCharge(agent, inp, out)
    tool = lambda agent, name: ToolCharge(agent, name)

    happy: tuple[ChargeEvent, ...] = (
        llm("researcher", 400, 200),
        tool("researcher", "search"),
        llm("writer", 500, 300),
        tool("writer", "draft"),
        llm("reviewer", 300, 100),
    )
    # max_steps=3 时第 4 步爆
    step_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 100, 50),
        tool("researcher", "search"),
        llm("writer", 100, 50),
        llm("reviewer", 100, 50),
    )
    # 默认 max_tokens=6000：累计会在第 3 次 LLM 爆
    token_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 2500, 500),
        llm("writer", 2000, 400),
        llm("reviewer", 1500, 300),
    )
    # 配合 default_case_configs()["cost_limit"]：首笔可入账，第二笔费用超限
    cost_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 400, 400),
        llm("writer", 400, 400),
        llm("reviewer", 400, 400),
    )
    # 三角色各来一轮，展示放大（默认预算内应 ok）
    amplify: tuple[ChargeEvent, ...] = (
        llm("researcher", 600, 200),
        tool("researcher", "search"),
        llm("writer", 600, 200),
        tool("writer", "draft"),
        llm("reviewer", 600, 200),
        tool("reviewer", "review"),
    )
    return {
        "happy": happy,
        "step_limit": step_limit,
        "token_limit": token_limit,
        "cost_limit": cost_limit,
        "amplify": amplify,
    }


def run_demo_suite(
    *,
    config: BudgetConfig | None = None,
    case_configs: Mapping[str, BudgetConfig] | None = None,
) -> dict[str, SessionResult]:
    """跑全部演示用例。

    TODO:
    - 默认 config = BudgetConfig()
    - 若 case_configs 提供某 case 的专用配置，优先用它
      （step_limit / cost_limit 需要更紧的限额才能演示爆表）
    """
    raise NotImplementedError


def default_case_configs() -> dict[str, BudgetConfig]:
    """演示用紧预算：step_limit 与 cost_limit。"""
    return {
        "step_limit": BudgetConfig(max_steps=3, max_tokens=50_000, max_cost_usd=1.0),
        "cost_limit": BudgetConfig(
            max_steps=20,
            max_tokens=50_000,
            max_cost_usd=0.01,
            input_per_1k=0.005,
            output_per_1k=0.015,
        ),
    }


def render_budget_report(results: Mapping[str, SessionResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题。"""
    # TODO: 生成 markdown；统计每条结果；明日预告写 Day 79
    raise NotImplementedError
