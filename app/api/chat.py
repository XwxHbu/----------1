"""POST /chat 与 /chat/stream"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.dependencies import get_router
from app.services.agent_service import AgentService

router = APIRouter()


class ChatRequest(BaseModel):
    messages: list[dict]
    record_id: int | None = None
    use_cloud: bool | None = None


@router.post("/chat")
async def chat(req: ChatRequest, llm_router=Depends(get_router)):
    agent = AgentService(llm_router)
    try:
        return await agent.run(req.messages, use_cloud=req.use_cloud)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat] unexpected error: {type(e).__name__}: {e}")
        raise HTTPException(503, "当前服务繁忙，请稍后重试")


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, llm_router=Depends(get_router)):
    agent = AgentService(llm_router)

    async def gen():
        try:
            async for chunk in agent.run_stream(req.messages, use_cloud=req.use_cloud):
                yield chunk
        except HTTPException as e:
            yield e.detail or "当前服务繁忙，请稍后重试"
        except Exception as e:
            print(f"[chat_stream] error: {type(e).__name__}: {e}")
            yield "当前服务繁忙，请稍后重试"

    return StreamingResponse(
        gen(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )