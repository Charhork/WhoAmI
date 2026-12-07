"""统一消息模型。"""
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Message:
    id: Optional[str]
    role: str          # user | assistant
    text: str
    ts: Optional[str] = None
    meta: dict = field(default_factory=dict)


@dataclass
class SessionRef:
    id: str
    title: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    meta: dict = field(default_factory=dict)


@dataclass
class Page:
    messages: list
    next_cursor: Optional[dict] = None
    has_more: bool = False
