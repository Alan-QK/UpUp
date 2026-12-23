"""Day 79 练习：演示脚本与样例任务。

请完成 TODO，使 tests/ 全部通过。
全程只用标准库——不调用 LLM。

提示：
- 数据类与常量已给齐
- 先实现 build_sample_tasks / plan_beats
- 再实现 run_sample_task / run_demo_suite
- 最后补提词卡、完整脚本与学习报告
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
    # TODO: 构造并返回 (happy, guarded) 两个 SampleTask
    raise NotImplementedError


def get_sample_task(task_id: str) -> SampleTask:
    """按 id 取样例任务。"""
    # TODO: 在 build_sample_tasks() 里查找；找不到 raise KeyError
    raise NotImplementedError


def plan_beats(task: SampleTask) -> tuple[DemoBeat, ...]:
    """按任务类型生成固定口播拍点（可测、可复述）。

    happy：动作序列必须等于 HAPPY_ACTIONS，并覆盖 crew/hitl/budget。
    guarded：动作序列必须等于 GUARDED_ACTIONS，并覆盖 loop_guard/budget。
    """
    # TODO: 按 task.kind 返回 DemoBeat 元组
    raise NotImplementedError


def features_from_beats(beats: Sequence[DemoBeat]) -> tuple[str, ...]:
    """按首次出现顺序收集特性标签。"""
    # TODO
    raise NotImplementedError


def estimate_duration(beats: Sequence[DemoBeat]) -> int:
    """口播总秒数。"""
    # TODO
    raise NotImplementedError


def run_sample_task(task_id: str) -> DemoRunResult:
    """跑一条样例：生成拍点并给出终态。

    happy → STATUS_COMPLETED；guarded → STATUS_ABORTED_GUARD。
    需校验动作序列与必需特性。
    """
    # TODO
    raise NotImplementedError


def run_demo_suite() -> dict[str, DemoRunResult]:
    """跑全部样例任务。"""
    # TODO
    raise NotImplementedError


def total_demo_duration(results: Mapping[str, DemoRunResult] | None = None) -> int:
    """两条样例口播合计秒数。"""
    # TODO
    raise NotImplementedError


def render_cue_card(result: DemoRunResult) -> str:
    """单条任务的提词卡（给讲的人看）。"""
    # TODO: 含 task 元信息与带时间轴的口播拍点
    raise NotImplementedError


def render_trace(result: DemoRunResult) -> str:
    """简洁 trace，便于 CLI 打印。"""
    # TODO: 每行 "{i}. {action} [{feature}]"
    raise NotImplementedError


def summarize_result(result: DemoRunResult) -> dict[str, object]:
    """结构化摘要。"""
    # TODO: task_id/status/duration_sec/features/beat_count
    raise NotImplementedError


def render_demo_script(results: Mapping[str, DemoRunResult] | None = None) -> str:
    """完整演示脚本（两任务串联，约 3 分钟）。"""
    # TODO
    raise NotImplementedError


def render_learning_report(results: Mapping[str, DemoRunResult] | None = None) -> str:
    """学习报告。必须包含 REQUIRED_REPORT_SECTIONS，并提到 Day 80。"""
    # TODO
    raise NotImplementedError
