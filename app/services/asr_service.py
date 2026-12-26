"""语音识别：只走本地常驻 ASR 服务（app.tools.asr_cli）"""
import httpx
from fastapi import HTTPException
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

class ASRService:
    async def transcribe(self, audio_bytes: bytes, filename: str = "audio.webm") -> dict:
        return await self._local_http(audio_bytes, filename)

    async def _local_http(self, audio: bytes, filename: str) -> dict:
        base = (settings.local_asr_base or "http://127.0.0.1:7861").rstrip("/")
        url = f"{base}/transcribe"
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    url,
                    files={"file": (filename, audio, "application/octet-stream")},
                    data={"language": "Chinese", "max_new_tokens": "512"},
                )
        except Exception as e:
            print(f"[ASR] local request failed: {type(e).__name__}: {e}")
            raise HTTPException(503, f"本地语音识别服务不可用：{type(e).__name__}: {e}")

        if resp.status_code >= 400:
            body = resp.text[:300]
            print(f"[ASR] local error {resp.status_code}: {body}")
            raise HTTPException(502, f"本地语音识别失败：{body}")

        return resp.json()
