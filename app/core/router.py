"""LLMRouter：云端优先 + 本地兜底

切换规则：
- 连接错误 / 超时 / 5xx / 本地协议错误 -> 标记云端失败，走本地
- 4xx -> 直接抛出，不兜底（请求本身有问题）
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

    def _cloud_key(self) -> str:
        """清洗并返回云端 API Key，去除首尾空白和换行。"""
        return (self.cfg.cloud_api_key or "").strip()

    def _cloud_available(self) -> bool:
        # 没有有效 key 时不尝试云端，直接走本地
        if not self._cloud_key():
            return False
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
        """统一入口：云端优先，失败切本地"""
        if self._cloud_available():
            try:
                return await self._call(
                    base=self.cfg.cloud_base_url,
                    key=self._cloud_key(),
                    payload=payload,
                    timeout=self.cfg.cloud_timeout,
                    stream=stream,
                )
            except (httpx.ConnectError, httpx.TimeoutException, httpx.LocalProtocolError):
                self._mark_cloud_failed()
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500:
                    self._mark_cloud_failed()
                else:
                    raise HTTPException(e.response.status_code, e.response.text)

        # 本地兜底
        local_payload = dict(payload)
        if vision:
            local_payload["model"] = self.cfg.local_vision_model
        else:
            local_payload["model"] = self.cfg.local_model

        try:
            return await self._call(
                base=self.cfg.local_base_url,
                key="ollama",
                payload=local_payload,
                timeout=self.cfg.local_timeout,
                stream=stream,
            )
        except Exception:
            raise HTTPException(503, "云端与本地模型均不可用，请稍后重试")

    async def _call(self, base: str, key: str, payload: dict, timeout: float, stream: bool):
        headers = {"Content-Type": "application/json"}
        clean_key = (key or "").strip()
        if clean_key:
            headers["Authorization"] = f"Bearer {clean_key}"

        if stream:
            # 返回一个已进入流式上下文的响应对象，由上层消费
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
            resp.raise_for_status()
            return resp.json()