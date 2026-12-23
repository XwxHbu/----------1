"""语音识别：请求本地常驻 ASR 服务（app.tools.asr_cli）"""
import httpx
from app.config import settings


class ASRService:
    async def transcribe(self, audio_bytes: bytes, filename: str = "audio.wav") -> dict:
        if settings.cloud_api_key:
            try:
                return await self._cloud(audio_bytes, filename)
            except Exception as e:
                print(f"[ASR] cloud failed: {type(e).__name__}: {e}")
        return await self._local_http(audio_bytes, filename)

    async def _cloud(self, audio: bytes, filename: str) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{settings.cloud_base_url}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.cloud_api_key}"},
                files={"file": (filename, audio, "audio/wav")},
            )
            resp.raise_for_status()
            return resp.json()

    async def _local_http(self, audio: bytes, filename: str) -> dict:
        url = f"{settings.local_asr_base}/transcribe"
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                url,
                files={"file": (filename, audio, "audio/wav")},
                data={"language": "Chinese", "max_new_tokens": "512"},
            )
            if resp.status_code >= 400:
                print(f"[ASR] local service error {resp.status_code}: {resp.text[:500]}")
            resp.raise_for_status()
            return resp.json()