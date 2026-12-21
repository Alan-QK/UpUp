"""参考实现：请先自己完成 exercise/ 再对照。

Day 78 · 多智能体成本控制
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
    """按千 token 单价估算费用（美元）。"""
    return (
        event.input_tokens / 1000.0 * config.input_per_1k
        + event.output_tokens / 1000.0 * config.output_per_1k
    )


def estimate_event(
    event: ChargeEvent, config: BudgetConfig
) -> tuple[int, int, float]:
    """返回 (steps_delta, tokens_delta, cost_usd_delta)。"""
    if isinstance(event, LlmCharge):
        return (1, estimate_llm_tokens(event), estimate_llm_cost_usd(event, config))
    if isinstance(event, ToolCharge):
        return (1, 0, 0.0)
    raise TypeError(f"unsupported event type: {type(event)!r}")


def would_exceed(
    ledger: BudgetLedger,
    event: ChargeEvent,
    config: BudgetConfig,
    *,
    step_index: int,
) -> BudgetViolation | None:
    """若入账会超限，返回对应 Violation；否则 None。"""
    steps_delta, tokens_delta, cost_delta = estimate_event(event, config)

    if ledger.steps_used + steps_delta > config.max_steps:
        return BudgetViolation(
            reason=REASON_STEPS,
            detail=(
                f"steps {ledger.steps_used}+{steps_delta}"
                f" > max_steps={config.max_steps}"
            ),
            step_index=step_index,
        )

    if ledger.tokens_used + tokens_delta > config.max_tokens:
        return BudgetViolation(
            reason=REASON_TOKENS,
            detail=(
                f"tokens {ledger.tokens_used}+{tokens_delta}"
                f" > max_tokens={config.max_tokens}"
            ),
            step_index=step_index,
        )

    next_cost_micros = usd_to_micros(ledger.cost_usd) + usd_to_micros(cost_delta)
    if next_cost_micros > usd_to_micros(config.max_cost_usd):
        return BudgetViolation(
            reason=REASON_COST,
            detail=(
                f"cost_usd {micros_to_usd(usd_to_micros(ledger.cost_usd))}+"
                f"{micros_to_usd(usd_to_micros(cost_delta))}"
                f" > max_cost_usd={config.max_cost_usd}"
            ),
            step_index=step_index,
        )

    return None


def charge(
    ledger: BudgetLedger,
    event: ChargeEvent,
    config: BudgetConfig,
    *,
    step_index: int,
) -> BudgetViolation | None:
    """先 would_exceed；通过则写入全局与 per_agent；违规则账本不变。"""
    violation = would_exceed(ledger, event, config, step_index=step_index)
    if violation is not None:
        return violation

    steps_delta, tokens_delta, cost_delta = estimate_event(event, config)
    agent = event.agent

    ledger.steps_used += steps_delta
    ledger.tokens_used += tokens_delta
    # 用微美元累加再写回，降低漂移
    ledger.cost_usd = micros_to_usd(
        usd_to_micros(ledger.cost_usd) + usd_to_micros(cost_delta)
    )

    usage = ledger.per_agent.get(agent)
    if usage is None:
        usage = AgentUsage()
        ledger.per_agent[agent] = usage
    usage.steps += steps_delta
    usage.tokens += tokens_delta
    usage.cost_usd = micros_to_usd(
        usd_to_micros(usage.cost_usd) + usd_to_micros(cost_delta)
    )
    return None


def run_budgeted_session(
    events: Sequence[ChargeEvent],
    *,
    config: BudgetConfig | None = None,
) -> SessionResult:
    """逐步入账；任一预算触发 → budget_exceeded，后续不执行。"""
    config = config or BudgetConfig()
    ledger = BudgetLedger()
    trace: list[TraceEvent] = [TraceEvent("start", f"events={len(events)}")]
    violations: list[BudgetViolation] = []

    for idx, event in enumerate(events):
        if isinstance(event, LlmCharge):
            tokens = estimate_llm_tokens(event)
            cost = estimate_llm_cost_usd(event, config)
            trace.append(
                TraceEvent(
                    "charge_llm",
                    f"{event.agent} tokens={tokens} cost≈{cost:.6f}",
                )
            )
            violation = charge(ledger, event, config, step_index=idx)
            if violation is not None:
                violations.append(violation)
                trace.append(
                    TraceEvent("budget_trip", f"{violation.reason}:{violation.detail}")
                )
                trace.append(TraceEvent("abort", STATUS_BUDGET_EXCEEDED))
                return SessionResult(
                    status=STATUS_BUDGET_EXCEEDED,
                    steps_charged=ledger.steps_used,
                    tokens_charged=ledger.tokens_used,
                    cost_usd=ledger.cost_usd,
                    violations=tuple(violations),
                    trace=tuple(trace),
                    per_agent=dict(ledger.per_agent),
                )
            trace.append(TraceEvent("llm_ok", event.agent))
        elif isinstance(event, ToolCharge):
            trace.append(TraceEvent("charge_tool", f"{event.agent}.{event.tool}"))
            violation = charge(ledger, event, config, step_index=idx)
            if violation is not None:
                violations.append(violation)
                trace.append(
                    TraceEvent("budget_trip", f"{violation.reason}:{violation.detail}")
                )
                trace.append(TraceEvent("abort", STATUS_BUDGET_EXCEEDED))
                return SessionResult(
                    status=STATUS_BUDGET_EXCEEDED,
                    steps_charged=ledger.steps_used,
                    tokens_charged=ledger.tokens_used,
                    cost_usd=ledger.cost_usd,
                    violations=tuple(violations),
                    trace=tuple(trace),
                    per_agent=dict(ledger.per_agent),
                )
            trace.append(TraceEvent("tool_ok", event.tool))
        else:
            raise TypeError(f"unsupported event type: {type(event)!r}")

    trace.append(TraceEvent("done", STATUS_OK))
    return SessionResult(
        status=STATUS_OK,
        steps_charged=ledger.steps_used,
        tokens_charged=ledger.tokens_used,
        cost_usd=ledger.cost_usd,
        violations=tuple(violations),
        trace=tuple(trace),
        per_agent=dict(ledger.per_agent),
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
    step_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 100, 50),
        tool("researcher", "search"),
        llm("writer", 100, 50),
        llm("reviewer", 100, 50),
    )
    token_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 2500, 500),
        llm("writer", 2000, 400),
        llm("reviewer", 1500, 300),
    )
    cost_limit: tuple[ChargeEvent, ...] = (
        llm("researcher", 400, 400),
        llm("writer", 400, 400),
        llm("reviewer", 400, 400),
    )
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


def run_demo_suite(
    *,
    config: BudgetConfig | None = None,
    case_configs: Mapping[str, BudgetConfig] | None = None,
) -> dict[str, SessionResult]:
    """跑全部演示用例。"""
    base = config or BudgetConfig()
    overrides = dict(default_case_configs())
    if case_configs:
        overrides.update(dict(case_configs))
    results: dict[str, SessionResult] = {}
    for name, events in build_demo_cases().items():
        cfg = overrides.get(name, base)
        results[name] = run_budgeted_session(events, config=cfg)
    return results


def render_budget_report(results: Mapping[str, SessionResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题。"""
    results = dict(results) if results is not None else run_demo_suite()
    lines = [
        "# Day 78 学习报告｜多智能体成本控制",
        "",
        "## 何为多智能体成本控制",
        "给多智能体运行时加全局 step / token / 费用预算，防止角色协作把账单放大到失控。",
        "",
        "## 与步数上限/循环护栏的差别",
        "Day47 的 max_steps 防无限循环硬顶；Day77 模式检测防空转；Day78 预算账本按用量托底，关注「还花得起吗」。三层应并存。",
        "",
        "## 三层预算规则",
        f"- steps：全局最多 {DEFAULT_MAX_STEPS} 步（演示 step_limit 用更紧配置）",
        f"- tokens：全局最多 {DEFAULT_MAX_TOKENS} token",
        f"- cost：全局最多约 ${DEFAULT_MAX_COST_USD}（按 input/output 千 token 单价估价）",
        "- 检查顺序固定：steps → tokens → cost；超限步不入账",
        "",
        "## 今日演示统计",
    ]
    for name, result in results.items():
        sm = summarize_result(result)
        reason = sm["violation_reason"] or "-"
        lines.append(
            f"- {name} → {sm['status']} "
            f"(steps={sm['steps_charged']}, tokens={sm['tokens_charged']}, "
            f"cost≈{sm['cost_usd']:.6f}, violation={reason})"
        )
        if result.per_agent:
            parts = [
                f"{agent}:{usage.tokens}t/{usage.steps}s"
                for agent, usage in sorted(result.per_agent.items())
            ]
            lines.append(f"  - per-agent: {', '.join(parts)}")
    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 79｜演示脚本与样例任务：把 HITL / 循环护栏 / 预算控制串成可讲 3 分钟的 demo。",
            "",
        ]
    )
    text = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in text:
            raise RuntimeError(f"missing report section: {section}")
    return text
