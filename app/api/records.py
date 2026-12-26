"""GET/POST/DELETE /records、/conversations 与 /messages"""
from fastapi import APIRouter, Depends, HTTPException, Query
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


class ImportMessage(BaseModel):
    role: str = "user"
    content: str = ""


class ConversationImport(BaseModel):
    title: str = "导入对话"
    messages: list[ImportMessage]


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
def create_conversation(
    body: ConversationCreate, session: Session = Depends(get_session)
):
    return db_service.create_conversation(session, body.title)


@router.post("/conversations/import")
def import_conversation(body: ConversationImport, session: Session = Depends(get_session)):
    # 以第一条用户消息作为标题
    first_user = next(
        (m.content.strip() for m in body.messages if m.role == "user" and m.content.strip()),
        "导入对话",
    )
    title = first_user[:20]

    conv = db_service.create_conversation(session, title)
    for m in body.messages:
        db_service.add_message(
            session=session,
            record_id=None,
            role=m.role if m.role in ("user", "assistant", "system") else "user",
            content=m.content,
            image_url=None,
            conversation_id=conv.id,
        )
    return {"conversation_id": conv.id, "count": len(body.messages), "title": title}


@router.get("/conversations/{conv_id}/export")
def export_conversation(
    conv_id: int,
    fmt: str = Query("markdown", description="markdown | txt | json"),
    message_ids: str | None = Query(None, description="逗号分隔的消息ID，留空导出全部"),
    session: Session = Depends(get_session),
):
    conv = db_service.get_conversation(session, conv_id)
    if not conv:
        raise HTTPException(404, "会话不存在")

    msgs = db_service.list_messages(session, conversation_id=conv_id)
    if message_ids:
        ids = {int(x) for x in message_ids.split(",") if x.strip().isdigit()}
        msgs = [m for m in msgs if m.id in ids]

    title = conv.title or "会话"

    if fmt == "json":
        content = {
            "title": title,
            "created_at": str(conv.created_at),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "image_url": m.image_url,
                    "created_at": str(m.created_at),
                }
                for m in msgs
            ],
        }
        return {"format": "json", "title": title, "content": content}

    if fmt == "txt":
        lines = [title, f"时间：{conv.created_at}", ""]
        for m in msgs:
            role = "用户" if m.role == "user" else "助手"
            if m.image_url:
                lines.append(f"{role}：[图片]")
            if m.content:
                lines.append(f"{role}：{m.content}")
            lines.append("")
        return {"format": "txt", "title": title, "content": "\n".join(lines)}

    lines = [f"# {title}", f"时间：{conv.created_at}", ""]
    for m in msgs:
        role = "用户" if m.role == "user" else "助手"
        if m.image_url:
            lines.append(f"**{role}**：[图片]")
        if m.content:
            lines.append(f"**{role}**：{m.content}")
        lines.append("")
    return {"format": "markdown", "title": title, "content": "\n".join(lines)}


@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: int, session: Session = Depends(get_session)):
    if not db_service.delete_conversation(session, conv_id):
        raise HTTPException(404, "会话不存在")
    return {"deleted": True}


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