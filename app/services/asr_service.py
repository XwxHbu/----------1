"""语音识别：通过 HTTP 调用本地 NPU ASR 服务，并做农业领域同音纠错"""
import httpx
from app.config import settings

# 农业领域常见同音误识纠错映射，可按演示话术继续补充
ASR_CORRECTIONS = {
    "白夜病": "白粉病",
    "白叶病": "白粉病",
    "白粉并": "白粉病",
    "晚役病": "晚疫病",
    "晚一病": "晚疫病",
    "代森猛锌": "代森锰锌",
    "代森蒙锌": "代森锰锌",
    "甲双灵": "甲霜灵",
    "甲霜林": "甲霜灵",
    "嘧菌脂": "嘧菌酯",
}


def correct_asr_text(text: str) -> str:
    for wrong, right in ASR_CORRECTIONS.items():
        text = text.replace(wrong, right)
    return text


class ASRService:
    async def transcribe(self, audio_bytes: bytes, filename: str = "audio.wav") -> dict:
        base = settings.local_asr_base.rstrip("/")
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{base}/transcribe",
                files={"file": (filename, audio_bytes, "audio/wav")},
                data={"language": "Chinese", "max_new_tokens": "512"},
            )
            resp.raise_for_status()
            data = resp.json()
            raw_text = data.get("text", "")
            return {"text": correct_asr_text(raw_text), "raw_text": raw_text}