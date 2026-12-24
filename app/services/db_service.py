"""问诊记录、会话与对话消息 CRUD"""
from datetime import datetime, timezone
from sqlmodel import Session, select
from app.models.diagnosis import DiagnosisRecord
from app.models.message import ChatMessage
from app.models.conversation import Conversation


def create_diagnosis(session: Session, **kwargs) -> DiagnosisRecord:
    record = DiagnosisRecord(**kwargs)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def list_diagnoses(session: Session, limit: int = 50) -> list[DiagnosisRecord]:
    return list(
        session.exec(
            select(DiagnosisRecord).order_by(DiagnosisRecord.id.desc()).limit(limit)
        )
    )


def get_diagnosis(session: Session, record_id: int) -> DiagnosisRecord | None:
    return session.get(DiagnosisRecord, record_id)


def delete_diagnosis(session: Session, record_id: int) -> bool:
    record = session.get(DiagnosisRecord, record_id)
    if not record:
        return False
    session.delete(record)
    session.commit()
    return True


def create_conversation(session: Session, title: str = "新对话") -> Conversation:
    conv = Conversation(title=title)
    session.add(conv)
    session.commit()
    session.refresh(conv)
    return conv


def list_conversations(session: Session, limit: int = 50) -> list[Conversation]:
    return list(
        session.exec(
            select(Conversation).order_by(Conversation.updated_at.desc()).limit(limit)
        )
    )


def get_conversation(session: Session, conv_id: int) -> Conversation | None:
    return session.get(Conversation, conv_id)


def delete_conversation(session: Session, conv_id: int) -> bool:
    conv = session.get(Conversation, conv_id)
    if not conv:
        return False
    msgs = list(
        session.exec(select(ChatMessage).where(ChatMessage.conversation_id == conv_id))
    )
    for m in msgs:
        session.delete(m)
    session.delete(conv)
    session.commit()
    return True


def touch_conversation(session: Session, conv_id: int, title: str | None = None) -> None:
    conv = session.get(Conversation, conv_id)
    if not conv:
        return
    if title and (not conv.title or conv.title == "新对话"):
        conv.title = title[:20]
    conv.updated_at = datetime.now(timezone.utc)
    session.add(conv)
    session.commit()


def _derive_title(role: str, content: str, image_url: str | None) -> str | None:
    if role != "user":
        return None
    text = (content or "").strip()
    if text and text != "[图片]":
        return text[:20]
    if image_url:
        return "图片问诊"
    return None


def add_message(
    session: Session,
    record_id: int | None,
    role: str,
    content: str,
    image_url: str | None = None,
    conversation_id: int | None = None,
) -> ChatMessage:
    msg = ChatMessage(
        record_id=record_id,
        role=role,
        content=content,
        image_url=image_url,
        conversation_id=conversation_id,
    )
    session.add(msg)
    session.commit()
    session.refresh(msg)

    if conversation_id is not None and role == "user":
        title = _derive_title(role, content, image_url)
        touch_conversation(session, conversation_id, title)

    return msg


def list_messages(
    session: Session,
    record_id: int | None = None,
    conversation_id: int | None = None,
) -> list[ChatMessage]:
    stmt = select(ChatMessage)
    if record_id is not None:
        stmt = stmt.where(ChatMessage.record_id == record_id)
    if conversation_id is not None:
        stmt = stmt.where(ChatMessage.conversation_id == conversation_id)
    return list(session.exec(stmt.order_by(ChatMessage.id)))