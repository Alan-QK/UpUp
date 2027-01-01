"""进程内会话存储 —— Day 85（沿用 Day 84，业务已给齐）。"""

from __future__ import annotations

import uuid

from models import ChatMessage


class InMemorySessionStore:
    """内存会话库。"""

    def __init__(self) -> None:
        self._sessions: dict[str, list[ChatMessage]] = {}

    def resolve_session_id(self, session_id: str | None) -> str:
        """解析或签发 session_id，并确保桶存在。"""
        if session_id is None or not str(session_id).strip():
            sid = uuid.uuid4().hex
        else:
            sid = str(session_id).strip()
        self._sessions.setdefault(sid, [])
        return sid

    def has_session(self, session_id: str) -> bool:
        """会话是否已存在。"""
        return session_id in self._sessions

    def get_messages(self, session_id: str) -> list[ChatMessage]:
        """返回该会话消息副本；未知 id → []。"""
        msgs = self._sessions.get(session_id, [])
        return list(msgs)

    def append(self, session_id: str, role: str, content: str) -> None:
        """追加一条消息；若桶不存在则先创建。"""
        self._sessions.setdefault(session_id, []).append(
            ChatMessage(role=role, content=content)
        )

    def user_turn_count(self, session_id: str) -> int:
        """统计 user 消息条数；未知 id → 0。"""
        return sum(1 for m in self._sessions.get(session_id, []) if m.role == "user")
