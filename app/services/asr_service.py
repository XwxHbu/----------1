"""语音识别：云端优先，本地 asr_cli.py 兜底"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from app.config import settings


class ASRService:
    async def transcribe(self, audio_bytes: bytes, filename: str = "audio.wav") -> dict:
        # 先尝试云端（如果配置了）
        if settings.cloud_api_key:
            try:
                return await self._cloud(audio_bytes, filename)
            except Exception as e:
                print(f"[ASR] cloud failed: {type(e).__name__}: {e}")

        # 本地 CLI 兜底
        return await self._local_cli(audio_bytes, filename)

    async def _cloud(self, audio: bytes, filename: str) -> dict:
        import httpx

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{settings.cloud_base_url}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.cloud_api_key}"},
                files={"file": (filename, audio, "audio/wav")},
                # 如果云端是 OpenAI 兼容接口，通常必须传 model；可在 settings 里加 cloud_model
                data={"model": getattr(settings, "cloud_model", "")},
            )
            if resp.status_code >= 400:
                print(f"[ASR] cloud error {resp.status_code}: {resp.text[:300]}")
            resp.raise_for_status()
            return resp.json()

    async def _local_cli(self, audio: bytes, filename: str) -> dict:
        suffix = Path(filename).suffix or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio)
            tmp_path = tmp.name

        try:
            # asr_service.py 在 app/services/，asr_cli.py 在 app/tools/
            cli_path = Path(__file__).resolve().parents[1] / "tools" / "asr_cli.py"
            if not cli_path.exists():
                raise FileNotFoundError(f"asr_cli.py not found: {cli_path}")

            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"

            def _run():
                return subprocess.run(
                    [sys.executable, str(cli_path), tmp_path],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=120,
                    cwd=str(cli_path.parent),
                    env=env,
                )

            result = await asyncio.to_thread(_run)

            if result.returncode != 0:
                err_text = (result.stderr or "")[-500:]
                print(f"[ASR] asr_cli failed (code {result.returncode}): {err_text}")
                raise RuntimeError(f"asr_cli failed: {err_text}")

            text = (result.stdout or "").strip()
            print(f"[ASR] stdout={text!r}")

            # 先整体解析；失败则倒序逐行找 JSON
            data = None
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                for line in reversed(text.splitlines()):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue

            if isinstance(data, dict) and "text" in data:
                return data

            # 兜底：过滤加载日志，取最后一行非空输出
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            lines = [l for l in lines if "加载" not in l and "就绪" not in l]
            return {"text": lines[-1] if lines else ""}

        finally:
            Path(tmp_path).unlink(missing_ok=True)