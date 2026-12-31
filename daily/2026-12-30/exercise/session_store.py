"""进程内会话存储 —— Day 84。

用 dict[str, list[ChatMessage]] 模拟「可替换」的会话后端。
请实现 InMemorySessionStore 的全部方法。
"""

from __future__ import annotations

import uuid

from models import ChatMessage


class InMemorySessionStore:
    """内存会话库。

    约定：
    1. resolve_session_id(None 或空白) → 新建 uuid4().hex，并创建空列表桶
    2. resolve_session_id(已有 id) → 原样返回；若桶不存在则创建空列表
    3. get_messages → 返回副本 list（修改返回值不影响内部）
    4. append → 追加 ChatMessage(role, content)
    5. user_turn_count → role == \"user\" 的条数
    6. has_session → id 是否已在内部字典中（resolve/append 后应为 True）
    """

    def __init__(self) -> None:
        self._sessions: dict[str, list[ChatMessage]] = {}

    def resolve_session_id(self, session_id: str | None) -> str:
        """解析或签发 session_id，并确保桶存在。"""
        # TODO: 实现
        raise NotImplementedError("实现 resolve_session_id")

    def has_session(self, session_id: str) -> bool:
        """会话是否已存在。"""
        # TODO: 实现
        raise NotImplementedError("实现 has_session")

    def get_messages(self, session_id: str) -> list[ChatMessage]:
        """返回该会话消息副本；未知 id → []。"""
        # TODO: 实现
        raise NotImplementedError("实现 get_messages")

    def append(self, session_id: str, role: str, content: str) -> None:
        """追加一条消息；若桶不存在则先创建。"""
        # TODO: 实现
        raise NotImplementedError("实现 append")

    def user_turn_count(self, session_id: str) -> int:
        """统计 user 消息条数；未知 id → 0。"""
        # TODO: 实现
        raise NotImplementedError("实现 user_turn_count")
