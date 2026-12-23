"""POST /chat"""
from fastapi import APIRouter, Depends, HTTPException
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
    try:
        result = await agent.run(req.messages)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat] unexpected error: {type(e).__name__}: {e}")
        raise HTTPException(503, "当前服务繁忙，请稍后重试")

    user_text = req.messages[-1].get("content", "") if req.messages else ""
    try:
        db_service.add_message(session, req.record_id, "user", str(user_text))
        db_service.add_message(session, req.record_id, "assistant", result.get("content", ""))
    except Exception as e:
        print(f"[chat] db save failed: {e}")

    return result