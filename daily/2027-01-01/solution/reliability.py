"""Day 86 参考实现：超时与取消原语。"""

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
    """服务级超时配置。"""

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
    """在限时内模拟耗时工作；期间可被取消。"""
    if work_seconds < 0:
        raise ValueError("work_seconds must be >= 0")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be > 0")
    if tick_seconds <= 0:
        raise ValueError("tick_seconds must be > 0")

    def _cancelled() -> bool:
        return is_cancelled is not None and is_cancelled()

    if work_seconds == 0:
        if _cancelled():
            raise RequestCancelledError("cancelled")
        return work()

    elapsed = 0.0
    while elapsed < work_seconds:
        if _cancelled():
            raise RequestCancelledError("cancelled")
        remaining_work = work_seconds - elapsed
        remaining_time = timeout_seconds - elapsed
        if remaining_time <= 0:
            raise UpstreamTimeoutError("upstream timeout")
        step = min(tick_seconds, remaining_work, remaining_time)
        sleep(step)
        elapsed += step
        if elapsed >= timeout_seconds and elapsed < work_seconds:
            raise UpstreamTimeoutError("upstream timeout")

    if _cancelled():
        raise RequestCancelledError("cancelled")
    return work()
