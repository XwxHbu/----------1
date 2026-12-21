"""问诊记录与对话消息 CRUD"""
from sqlmodel import Session, select
from app.models.diagnosis import DiagnosisRecord
from app.models.message import ChatMessage


def create_diagnosis(session: Session, **kwargs) -> DiagnosisRecord:
    record = DiagnosisRecord(**kwargs)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def list_diagnoses(session: Session, limit: int = 50) -> list[DiagnosisRecord]:
    return list(session.exec(select(DiagnosisRecord).order_by(DiagnosisRecord.id.desc()).limit(limit)))


def get_diagnosis(session: Session, record_id: int) -> DiagnosisRecord | None:
    return session.get(DiagnosisRecord, record_id)


def delete_diagnosis(session: Session, record_id: int) -> bool:
    record = session.get(DiagnosisRecord, record_id)
    if not record:
        return False
    session.delete(record)
    session.commit()
    return True


def add_message(session: Session, record_id: int | None, role: str, content: str) -> ChatMessage:
    msg = ChatMessage(record_id=record_id, role=role, content=content)
    session.add(msg)
    session.commit()
    session.refresh(msg)
    return msg


def list_messages(session: Session, record_id: int | None = None) -> list[ChatMessage]:
    stmt = select(ChatMessage)
    if record_id is not None:
        stmt = stmt.where(ChatMessage.record_id == record_id)
    return list(session.exec(stmt.order_by(ChatMessage.id)))