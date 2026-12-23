"""LLMRouter：云端优先 + 本地兜底

切换规则：
- 云端连接错误 / 超时 / 5xx / 429 限流 / 401/403 等不可用情况 -> 切本地
- 本地也不可用 -> 统一返回友好中文提示，不暴露原始报错
- 云端失败后进入冷却期，冷却结束允许试探重试
"""
import time
import httpx
from fastapi import HTTPException
from app.config import Settings


class LLMRouter:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self.cloud_healthy = True
        self.cloud_failed_at: float | None = None

    def _cloud_available(self) -> bool:
        if self.cloud_healthy:
            return True
        if self.cloud_failed_at and time.monotonic() - self.cloud_failed_at >= self.cfg.cooldown_seconds:
            self.cloud_healthy = True
            self.cloud_failed_at = None
            return True
        return False

    def _mark_cloud_failed(self):
        self.cloud_healthy = False
        self.cloud_failed_at = time.monotonic()

    async def chat(self, payload: dict, stream: bool = False, vision: bool = False):
        """统一入口：云端优先，不可用时切本地，均不可用返回友好提示"""
        last_cloud_error = None

        if self._cloud_available():
            try:
                return await self._call(
                    base=self.cfg.cloud_base_url,
                    key=self.cfg.cloud_api_key,
                    payload=payload,
                    timeout=self.cfg.cloud_timeout,
                    stream=stream,
                )
            except (httpx.ConnectError, httpx.TimeoutException) as e:
                last_cloud_error = f"{type(e).__name__}"
                self._mark_cloud_failed()
            except httpx.HTTPStatusError as e:
                last_cloud_error = f"HTTP {e.response.status_code}"
                # 429 限流、5xx、401/403 等都视为云端不可用，切本地
                self._mark_cloud_failed()
            except Exception as e:
                last_cloud_error = f"{type(e).__name__}"
                self._mark_cloud_failed()

        # 本地兜底
        local_payload = dict(payload)
        local_payload["model"] = (
            self.cfg.local_vision_model if vision else self.cfg.local_model
        )

        try:
            return await self._call(
                base=self.cfg.local_base_url,
                key="ollama",
                payload=local_payload,
                timeout=self.cfg.local_timeout,
                stream=stream,
            )
        except Exception as e:
            print(f"[LLMRouter] cloud={last_cloud_error}, local={type(e).__name__}: {e}")
            raise HTTPException(503, "当前服务繁忙，请稍后重试")

    async def _call(self, base: str, key: str, payload: dict, timeout: float, stream: bool):
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if stream:
            client = httpx.AsyncClient(timeout=timeout)
            req = client.build_request(
                "POST", f"{base}/chat/completions", json=payload, headers=headers
            )
            resp = await client.send(req, stream=True)
            if resp.status_code >= 400:
                await resp.aread()
                await resp.aclose()
                await client.aclose()
                resp.raise_for_status()
            return resp

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{base}/chat/completions", json=payload, headers=headers
            )
            if resp.status_code >= 400:
                raise httpx.HTTPStatusError(
                    f"HTTP {resp.status_code}",
                    request=resp.request,
                    response=resp,
                )
            return resp.json()