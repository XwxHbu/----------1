"""POST /chat"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.dependencies import get_router
from app.services.agent_service import AgentService

router = APIRouter()


class ChatRequest(BaseModel):
    messages: list[dict]


@router.post("/chat")
async def chat(req: ChatRequest, llm_router=Depends(get_router)):
    agent = AgentService(llm_router)
    return await agent.run(req.messages)