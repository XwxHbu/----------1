"""POST /chat"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session
from app.dependencies import get_router
from app.services.agent_service import AgentService
from app.db.database import get_session
from app.services import db_service

router = APIRouter()


class ChatRequest(BaseModel):
    messages: list[dict]
    record_id: int | None = None


@router.post("/chat")
async def chat(req: ChatRequest, llm_router=Depends(get_router), session: Session = Depends(get_session)):
    agent = AgentService(llm_router)
    result = await agent.run(req.messages)
    user_text = req.messages[-1].get("content", "") if req.messages else ""
    db_service.add_message(session, req.record_id, "user", str(user_text))
    db_service.add_message(session, req.record_id, "assistant", result.get("content", ""))
    return result