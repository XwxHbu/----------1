"""POST /asr"""
from fastapi import APIRouter, UploadFile, File
from app.services.asr_service import ASRService

router = APIRouter()


@router.post("/asr")
async def transcribe(file: UploadFile = File(...)):
    audio = await file.read()
    service = ASRService()
    result = await service.transcribe(audio, file.filename or "audio.wav")
    return result