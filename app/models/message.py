"""ChatMessage 表"""
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ChatMessage(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int | None = Field(default=None, foreign_key="conversation.id")
    record_id: int | None = Field(default=None, foreign_key="diagnosisrecord.id")
    role: str = Field(default="user")
    content: str = Field(default="")
    image_url: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)