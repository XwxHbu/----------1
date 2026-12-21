"""ChatMessage 表"""
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chatmessage"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    record_id: int | None = Field(default=None, foreign_key="diagnosisrecord.id")
    role: str = Field(default="user")
    content: str = Field(default="")
    created_at: datetime = Field(default_factory=utc_now)