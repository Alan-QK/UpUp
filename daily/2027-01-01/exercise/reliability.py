"""Day 86 练习：超时与取消原语。

请完成 TODO，使 tests/ 全部通过。
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")


class UpstreamTimeoutError(TimeoutError):
    """上游（LLM / 工具）在截止时间前未完成。"""


class RequestCancelledError(Exception):
    """客户端已取消（断开连接 / Abort）。"""


@dataclass(frozen=True)
class TimeoutSettings:
    """服务级超时配置。

    - chat_timeout_seconds：单次对话上游最长等待
    - tick_seconds：模拟等待时的步进粒度（越小越灵敏，测试可调大一点加快）
    """

    chat_timeout_seconds: float = 2.0
    tick_seconds: float = 0.05

    def __post_init__(self) -> None:
        if self.chat_timeout_seconds <= 0:
            raise ValueError("chat_timeout_seconds must be > 0")
        if self.tick_seconds <= 0:
            raise ValueError("tick_seconds must be > 0")


def call_with_timeout(
    work: Callable[[], T],
    *,
    work_seconds: float,
    timeout_seconds: float,
    is_cancelled: Callable[[], bool] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    tick_seconds: float = 0.05,
) -> T:
    """在限时内模拟耗时工作；期间可被取消。

    规则（请严格按此实现，测试会锁死行为）：

    1. `work_seconds < 0` → `ValueError("work_seconds must be >= 0")`
    2. `timeout_seconds <= 0` → `ValueError("timeout_seconds must be > 0")`
    3. `tick_seconds <= 0` → `ValueError("tick_seconds must be > 0")`
    4. 若 `work_seconds == 0`：
       - 先检查一次 cancel（若 `is_cancelled` 存在且返回 True）→ `RequestCancelledError("cancelled")`
       - 否则直接 `return work()`
    5. 若 `work_seconds > 0`：用局部变量 `elapsed = 0.0`，循环直到 `elapsed >= work_seconds`：
       a. 每轮开头：若 `is_cancelled` 存在且返回 True → `RequestCancelledError("cancelled")`
       b. 令 `remaining_work = work_seconds - elapsed`
       c. 令 `remaining_time = timeout_seconds - elapsed`
       d. 若 `remaining_time <= 0` → `UpstreamTimeoutError("upstream timeout")`
       e. 令 `step = min(tick_seconds, remaining_work, remaining_time)`
       f. `sleep(step)`；`elapsed += step`
       g. 睡完后再判断：若 `elapsed >= timeout_seconds` 且 `elapsed < work_seconds`
          → `UpstreamTimeoutError("upstream timeout")`
    6. 循环正常结束后（`elapsed >= work_seconds` 且未超时）：
       - 再检查一次 cancel；若取消 → `RequestCancelledError("cancelled")`
       - 否则 `return work()`
    7. 超时或取消路径上，**禁止**调用 `work()`
    """
    # TODO: 实现这里
    raise NotImplementedError
