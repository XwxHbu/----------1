"""LLMRouter：默认云端优先+本地兜底，也可强制云端或本地"""
import json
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

    async def chat(self, payload: dict, stream: bool = False, vision: bool = False, use_cloud: bool | None = None):
        """use_cloud=True 强制云端；False 强制本地；None 默认云端优先本地兜底"""
        if use_cloud is False:
            return await self._local_chat(payload, vision, stream)

        if use_cloud is True:
            try:
                return await self._call(
                    base=self.cfg.cloud_base_url,
                    key=self.cfg.cloud_api_key,
                    payload=payload,
                    timeout=self.cfg.cloud_timeout,
                    stream=False,
                )
            except Exception as e:
                print(f"[LLMRouter] forced cloud failed: {type(e).__name__}: {e}")
                return await self._local_chat(payload, vision, stream)

        # 默认：云端优先 + 本地兜底
        last_cloud_error = None
        if self._cloud_available():
            try:
                return await self._call(
                    base=self.cfg.cloud_base_url,
                    key=self.cfg.cloud_api_key,
                    payload=payload,
                    timeout=self.cfg.cloud_timeout,
                    stream=False,
                )
            except (httpx.ConnectError, httpx.TimeoutException) as e:
                last_cloud_error = type(e).__name__
                self._mark_cloud_failed()
            except httpx.HTTPStatusError as e:
                last_cloud_error = f"HTTP {e.response.status_code}"
                self._mark_cloud_failed()
            except Exception as e:
                last_cloud_error = type(e).__name__
                self._mark_cloud_failed()

        try:
            return await self._local_chat(payload, vision, stream)
        except Exception as e:
            print(f"[LLMRouter] cloud={last_cloud_error}, local={type(e).__name__}: {e}")
            raise HTTPException(503, "当前服务繁忙，请稍后重试")

    async def chat_stream(self, payload: dict, vision: bool = False, use_cloud: bool | None = None):
        if use_cloud is False:
            async for chunk in self._local_stream(payload, vision):
                yield chunk
            return

        if use_cloud is True:
            try:
                resp = await self._call(
                    base=self.cfg.cloud_base_url,
                    key=self.cfg.cloud_api_key,
                    payload={**payload, "stream": True},
                    timeout=self.cfg.cloud_timeout,
                    stream=True,
                )
                async for chunk in self._iter_sse(resp):
                    yield chunk
                return
            except Exception as e:
                print(f"[LLMRouter] forced cloud stream failed: {type(e).__name__}: {e}")
                async for chunk in self._local_stream(payload, vision):
                    yield chunk
                return
            except Exception as e:
                print(f"[LLMRouter] cloud stream failed: {type(e).__name__}: {e}")
                self._mark_cloud_failed()

        async for chunk in self._local_stream(payload, vision):
            yield chunk

    async def _local_chat(self, payload: dict, vision: bool, stream: bool):
        local_payload = dict(payload)
        local_payload["model"] = self.cfg.local_vision_model if vision else self.cfg.local_model
        try:
            return await self._call(
                base=self.cfg.local_base_url,
                key="ollama",
                payload=local_payload,
                timeout=self.cfg.local_timeout,
                stream=False,
            )
        except Exception as e:
            print(f"[LLMRouter] local failed: {type(e).__name__}: {e}")
            raise HTTPException(503, "本地模型不可用，请检查 Ollama")

    async def _local_stream(self, payload: dict, vision: bool):
        local_payload = {**payload, "stream": True}
        local_payload["model"] = self.cfg.local_vision_model if vision else self.cfg.local_model
        try:
            resp = await self._call(
                base=self.cfg.local_base_url,
                key="ollama",
                payload=local_payload,
                timeout=self.cfg.local_timeout,
                stream=True,
            )
            async for chunk in self._iter_sse(resp):
                yield chunk
        except Exception as e:
            print(f"[LLMRouter] local stream failed: {type(e).__name__}: {e}")
            raise HTTPException(503, "本地模型不可用，请检查 Ollama")

    async def _iter_sse(self, resp: httpx.Response):
        try:
            async for line in resp.aiter_lines():
                if not line:
                    continue
                if line.startswith("data:"):
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    choices = data.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        yield content
        finally:
            await resp.aclose()
            if getattr(resp, "_client", None):
                await resp._client.aclose()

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
                raise httpx.HTTPStatusError(
                    f"HTTP {resp.status_code}",
                    request=resp.request,
                    response=resp,
                )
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