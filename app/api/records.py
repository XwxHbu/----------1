"""GET/POST/DELETE /records、/conversations 与 /messages"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session
from app.db.database import get_session
from app.services import db_service

router = APIRouter()


class DiagnosisCreate(BaseModel):
    disease: str = ""
    crop: str = ""
    symptoms: str = ""
    treatment: str = ""
    image_path: str | None = None


class ConversationCreate(BaseModel):
    title: str = "新对话"


class MessageCreate(BaseModel):
    record_id: int | None = None
    conversation_id: int | None = None
    role: str = "user"
    content: str = ""
    image_url: str | None = None


@router.get("/records")
def list_records(session: Session = Depends(get_session)):
    return db_service.list_diagnoses(session)


@router.post("/records")
def create_record(body: DiagnosisCreate, session: Session = Depends(get_session)):
    return db_service.create_diagnosis(session, **body.model_dump())


@router.get("/records/{record_id}")
def get_record(record_id: int, session: Session = Depends(get_session)):
    record = db_service.get_diagnosis(session, record_id)
    if not record:
        raise HTTPException(404, "记录不存在")
    return record


@router.delete("/records/{record_id}")
def delete_record(record_id: int, session: Session = Depends(get_session)):
    if not db_service.delete_diagnosis(session, record_id):
        raise HTTPException(404, "记录不存在")
    return {"deleted": True}


@router.get("/conversations")
def list_conversations(session: Session = Depends(get_session)):
    return db_service.list_conversations(session)


@router.post("/conversations")
def create_conversation(body: ConversationCreate, session: Session = Depends(get_session)):
    return db_service.create_conversation(session, body.title)


@router.get("/messages")
def list_messages(
    record_id: int | None = None,
    conversation_id: int | None = None,
    limit: int = 200,
    session: Session = Depends(get_session),
):
    msgs = db_service.list_messages(
        session, record_id=record_id, conversation_id=conversation_id
    )
    return msgs[-limit:]


@router.post("/messages")
def create_message(body: MessageCreate, session: Session = Depends(get_session)):
    return db_service.add_message(
        session,
        body.record_id,
        body.role,
        body.content,
        body.image_url,
        body.conversation_id,
    )