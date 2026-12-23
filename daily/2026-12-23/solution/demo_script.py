"""参考实现：请先自己完成 exercise/ 再对照。

Day 79 · 演示脚本与样例任务
把 Week 16 的 HITL / 循环护栏 / 预算控制串成可讲约 3 分钟的 demo。
全程只用标准库——不调用 LLM。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

# --- 特性标签 / 任务状态 ---

FEATURE_CREW = "crew"
FEATURE_HITL = "hitl"
FEATURE_LOOP = "loop_guard"
FEATURE_BUDGET = "budget"
VALID_FEATURES = frozenset(
    {FEATURE_CREW, FEATURE_HITL, FEATURE_LOOP, FEATURE_BUDGET}
)

KIND_HAPPY = "happy"
KIND_GUARDED = "guarded"
VALID_KINDS = frozenset({KIND_HAPPY, KIND_GUARDED})

STATUS_COMPLETED = "completed"
STATUS_ABORTED_GUARD = "aborted_guard"

TASK_HAPPY_ID = "happy_publish"
TASK_GUARDED_ID = "guarded_abort"

# 两条样例合计口播时长目标（秒）
TARGET_TOTAL_MIN_SEC = 150
TARGET_TOTAL_MAX_SEC = 210

REQUIRED_REPORT_SECTIONS = (
    "何为可演示脚本",
    "两条样例任务",
    "三分钟口播结构",
    "今日演示统计",
    "明日预告",
)

HAPPY_ACTIONS = (
    "intro",
    "research",
    "write",
    "review",
    "hitl_pending",
    "hitl_approve",
    "publish",
    "outro",
)

GUARDED_ACTIONS = (
    "intro",
    "research",
    "research_repeat",
    "loop_trip",
    "budget_note",
    "outro_lesson",
)


@dataclass(frozen=True)
class SampleTask:
    """一条可演示样例任务。"""

    task_id: str
    title: str
    kind: str
    audience_hook: str
    goal: str

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id must be non-empty str")
        if not isinstance(self.title, str) or len(self.title.strip()) < 4:
            raise ValueError("title must be str with len >= 4")
        if self.kind not in VALID_KINDS:
            raise ValueError(f"invalid kind: {self.kind}")
        if not isinstance(self.audience_hook, str) or not self.audience_hook.strip():
            raise ValueError("audience_hook must be non-empty str")
        if not isinstance(self.goal, str) or len(self.goal.strip()) < 8:
            raise ValueError("goal must be str with len >= 8")


@dataclass(frozen=True)
class DemoBeat:
    """演示中的一拍：动作 + 口播 + 时长 + 高亮特性。"""

    action: str
    speaker_line: str
    seconds: int
    feature: str

    def __post_init__(self) -> None:
        if not isinstance(self.action, str) or not self.action.strip():
            raise ValueError("action must be non-empty str")
        if not isinstance(self.speaker_line, str) or not self.speaker_line.strip():
            raise ValueError("speaker_line must be non-empty str")
        if not isinstance(self.seconds, int) or self.seconds < 1:
            raise ValueError("seconds must be int >= 1")
        if self.feature not in VALID_FEATURES:
            raise ValueError(f"invalid feature: {self.feature}")


@dataclass(frozen=True)
class DemoRunResult:
    """单条样例任务的演示结果。"""

    task_id: str
    status: str
    beats: tuple[DemoBeat, ...]
    features_shown: tuple[str, ...]
    duration_sec: int

    def __post_init__(self) -> None:
        if self.status not in {STATUS_COMPLETED, STATUS_ABORTED_GUARD}:
            raise ValueError(f"invalid status: {self.status}")
        if not isinstance(self.beats, tuple):
            raise TypeError("beats must be tuple")
        if not isinstance(self.features_shown, tuple):
            raise TypeError("features_shown must be tuple")
        for feat in self.features_shown:
            if feat not in VALID_FEATURES:
                raise ValueError(f"invalid feature in features_shown: {feat}")
        if self.duration_sec != sum(b.seconds for b in self.beats):
            raise ValueError("duration_sec must equal sum of beat seconds")


def build_sample_tasks() -> tuple[SampleTask, SampleTask]:
    """固定返回两条样例：happy_publish + guarded_abort。"""
    happy = SampleTask(
        task_id=TASK_HAPPY_ID,
        title="发布一篇带引用的调研短文",
        kind=KIND_HAPPY,
        audience_hook="先看一条完整闭环：研究 → 写作 → 审校 → 人审 → 发布",
        goal="在预算内完成三角色协作，并经 HITL 批准后发布",
    )
    guarded = SampleTask(
        task_id=TASK_GUARDED_ID,
        title="重复检索触发护栏中止",
        kind=KIND_GUARDED,
        audience_hook="再看一条「故意走歪」：重复工具调用被循环护栏拦住",
        goal="演示 loop_guard 早停，并口头点到预算账本仍在托底",
    )
    return happy, guarded


def get_sample_task(task_id: str) -> SampleTask:
    """按 id 取样例任务。"""
    for task in build_sample_tasks():
        if task.task_id == task_id:
            return task
    raise KeyError(f"unknown task_id: {task_id}")


def plan_beats(task: SampleTask) -> tuple[DemoBeat, ...]:
    """按任务类型生成固定口播拍点（可测、可复述）。"""
    if task.kind == KIND_HAPPY:
        # 合计 105s；与 guarded 相加约 186s（落在 150–210）
        return (
            DemoBeat(
                "intro",
                "开场：这是 research-crew 的 happy path，三角色各司其职。",
                12,
                FEATURE_CREW,
            ),
            DemoBeat(
                "research",
                "Researcher 检索语料，把 Finding 写上黑板，带着 source_id。",
                15,
                FEATURE_CREW,
            ),
            DemoBeat(
                "write",
                "Writer 只吃 findings 起草，不回头搜库——交接靠结构不是闲聊。",
                15,
                FEATURE_CREW,
            ),
            DemoBeat(
                "review",
                "Reviewer 只写审校意见，不改正文；长度与来源节都过了。",
                12,
                FEATURE_CREW,
            ),
            DemoBeat(
                "hitl_pending",
                "风险 medium：自动审校过了，但发布前必须等人点头。",
                12,
                FEATURE_HITL,
            ),
            DemoBeat(
                "hitl_approve",
                "人点 approve——现在才写入 published_body，不是模型自己说了算。",
                12,
                FEATURE_HITL,
            ),
            DemoBeat(
                "publish",
                "看一眼账本：steps / tokens / cost 都在限额内，先估价再入账。",
                15,
                FEATURE_BUDGET,
            ),
            DemoBeat(
                "outro",
                "收束：拓扑清楚、痕迹可回放、人审过门、预算没爆。",
                12,
                FEATURE_CREW,
            ),
        )
    if task.kind == KIND_GUARDED:
        # 合计 81s
        return (
            DemoBeat(
                "intro",
                "第二条样例：故意让 Researcher 用相同参数再搜一次。",
                12,
                FEATURE_CREW,
            ),
            DemoBeat(
                "research",
                "第一次 search 正常入账，trace 记下一笔。",
                12,
                FEATURE_CREW,
            ),
            DemoBeat(
                "research_repeat",
                "第二次完全相同的 search——指纹撞车。",
                12,
                FEATURE_LOOP,
            ),
            DemoBeat(
                "loop_trip",
                "loop_guard 判 exact_repeat：这一步不进历史、不写黑板，会话中止。",
                18,
                FEATURE_LOOP,
            ),
            DemoBeat(
                "budget_note",
                "旁白：就算没撞循环，全局预算也会在 steps→tokens→cost 顺序托底。",
                15,
                FEATURE_BUDGET,
            ),
            DemoBeat(
                "outro_lesson",
                "教训：演示要会讲失败路径；护栏触发本身就是产品能力。",
                12,
                FEATURE_LOOP,
            ),
        )
    raise ValueError(f"unsupported kind: {task.kind}")


def features_from_beats(beats: Sequence[DemoBeat]) -> tuple[str, ...]:
    """按首次出现顺序收集特性标签。"""
    seen: list[str] = []
    for beat in beats:
        if beat.feature not in seen:
            seen.append(beat.feature)
    return tuple(seen)


def estimate_duration(beats: Sequence[DemoBeat]) -> int:
    """口播总秒数。"""
    return sum(b.seconds for b in beats)


def run_sample_task(task_id: str) -> DemoRunResult:
    """跑一条样例：生成拍点并给出终态。"""
    task = get_sample_task(task_id)
    beats = plan_beats(task)
    duration = estimate_duration(beats)
    features = features_from_beats(beats)
    if task.kind == KIND_HAPPY:
        status = STATUS_COMPLETED
        required = {FEATURE_CREW, FEATURE_HITL, FEATURE_BUDGET}
        if not required.issubset(set(features)):
            raise RuntimeError(f"happy path missing features: {required - set(features)}")
        actions = tuple(b.action for b in beats)
        if actions != HAPPY_ACTIONS:
            raise RuntimeError("happy beat actions mismatch")
    else:
        status = STATUS_ABORTED_GUARD
        if FEATURE_LOOP not in features or FEATURE_BUDGET not in features:
            raise RuntimeError("guarded path must show loop_guard and budget")
        actions = tuple(b.action for b in beats)
        if actions != GUARDED_ACTIONS:
            raise RuntimeError("guarded beat actions mismatch")
    return DemoRunResult(
        task_id=task.task_id,
        status=status,
        beats=beats,
        features_shown=features,
        duration_sec=duration,
    )


def run_demo_suite() -> dict[str, DemoRunResult]:
    """跑全部样例任务。"""
    return {task.task_id: run_sample_task(task.task_id) for task in build_sample_tasks()}


def total_demo_duration(results: Mapping[str, DemoRunResult] | None = None) -> int:
    """两条样例口播合计秒数。"""
    results = dict(results) if results is not None else run_demo_suite()
    return sum(r.duration_sec for r in results.values())


def render_cue_card(result: DemoRunResult) -> str:
    """单条任务的提词卡（给讲的人看）。"""
    task = get_sample_task(result.task_id)
    lines = [
        f"# 提词卡 · {task.title}",
        "",
        f"- task_id: `{result.task_id}`",
        f"- kind: {task.kind}",
        f"- status: {result.status}",
        f"- duration: {result.duration_sec}s",
        f"- features: {', '.join(result.features_shown)}",
        f"- hook: {task.audience_hook}",
        "",
        "## 口播拍点",
    ]
    cursor = 0
    for beat in result.beats:
        start = cursor
        end = cursor + beat.seconds
        lines.append(
            f"- [{start:03d}-{end:03d}s] `{beat.action}` "
            f"({beat.feature}) {beat.speaker_line}"
        )
        cursor = end
    lines.append("")
    return "\n".join(lines)


def render_trace(result: DemoRunResult) -> str:
    """简洁 trace，便于 CLI 打印。"""
    return "\n".join(f"{i}. {b.action} [{b.feature}]" for i, b in enumerate(result.beats))


def summarize_result(result: DemoRunResult) -> dict[str, object]:
    """结构化摘要。"""
    return {
        "task_id": result.task_id,
        "status": result.status,
        "duration_sec": result.duration_sec,
        "features": list(result.features_shown),
        "beat_count": len(result.beats),
    }


def render_demo_script(results: Mapping[str, DemoRunResult] | None = None) -> str:
    """完整演示脚本（两任务串联，约 3 分钟）。"""
    results = dict(results) if results is not None else run_demo_suite()
    happy = results[TASK_HAPPY_ID]
    guarded = results[TASK_GUARDED_ID]
    total = total_demo_duration(results)
    lines = [
        "# research-crew 三分钟演示脚本",
        "",
        f"> 合计口播约 **{total} 秒**（目标 {TARGET_TOTAL_MIN_SEC}–{TARGET_TOTAL_MAX_SEC}）",
        "",
        "## 开场（10 秒内说清）",
        "今天演示的是多智能体调研写作流水线：谁检索、谁起草、谁审校、谁放行、谁托底。",
        "",
        f"## 样例一 · {get_sample_task(TASK_HAPPY_ID).title}",
        get_sample_task(TASK_HAPPY_ID).audience_hook,
        "",
    ]
    lines.extend(render_cue_card(happy).splitlines()[1:])
    lines.extend(
        [
            "",
            f"## 样例二 · {get_sample_task(TASK_GUARDED_ID).title}",
            get_sample_task(TASK_GUARDED_ID).audience_hook,
            "",
        ]
    )
    lines.extend(render_cue_card(guarded).splitlines()[1:])
    lines.extend(
        [
            "",
            "## 收束金句",
            "能演示失败护栏，比只演示成功发布更像工程。",
            "",
        ]
    )
    return "\n".join(lines)


def render_learning_report(results: Mapping[str, DemoRunResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS 五个二级标题。"""
    results = dict(results) if results is not None else run_demo_suite()
    total = total_demo_duration(results)
    lines = [
        "# Day 79 学习报告｜演示脚本与样例任务",
        "",
        "## 何为可演示脚本",
        "可演示脚本不是「多写几段 print」，而是固定拍点、固定时长、固定特性标签，"
        "让别人按提词卡复述也能讲清拓扑与护栏。",
        "",
        "## 两条样例任务",
        f"- `{TASK_HAPPY_ID}`：完整发布闭环（crew + HITL + 预算内）",
        f"- `{TASK_GUARDED_ID}`：重复检索触发 loop_guard，并旁白预算托底",
        "",
        "## 三分钟口播结构",
        "开场定位 → happy path 闭环 → guarded 失败路径 → 金句收束。"
        f" 今日两任务合计 {total}s。",
        "",
        "## 今日演示统计",
    ]
    for task_id, result in results.items():
        sm = summarize_result(result)
        lines.append(
            f"- {task_id} → {sm['status']} "
            f"(beats={sm['beat_count']}, {sm['duration_sec']}s, "
            f"features={','.join(sm['features'])})"  # type: ignore[arg-type]
        )
    lines.extend(
        [
            "",
            "## 明日预告",
            "Day 80｜里程碑：research-crew 验收——把协作拓扑、HITL、护栏与预算打磨进 projects/research-crew。",
            "",
        ]
    )
    text = "\n".join(lines)
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in text:
            raise RuntimeError(f"missing report section: {section}")
    if "Day 80" not in text:
        raise RuntimeError("report must mention Day 80")
    return text
