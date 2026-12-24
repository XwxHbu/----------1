"""POST /asr"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.asr_service import ASRService

router = APIRouter()


@router.post("/asr")
async def transcribe(file: UploadFile = File(...)):
    audio = await file.read()
    if not audio:
        raise HTTPException(400, "音频文件为空")

    service = ASRService()
    try:
        result = await service.transcribe(audio, file.filename or "audio.webm")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[asr] unexpected error: {type(e).__name__}: {e}")
        raise HTTPException(500, f"语音识别异常：{type(e).__name__}: {e}")

    return result