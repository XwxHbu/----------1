import pytest
import httpx
from app.config import Settings
from app.core.router import LLMRouter


@pytest.mark.asyncio
async def test_cloud_5xx_fallback_to_local(monkeypatch):
    cfg = Settings(cloud_api_key="test")
    router = LLMRouter(cfg)

    calls = []

    async def fake_call(base, key, payload, timeout, stream):
        calls.append(base)
        if base == cfg.cloud_base_url:
            req = httpx.Request("POST", base)
            resp = httpx.Response(500, request=req)
            raise httpx.HTTPStatusError("server error", request=req, response=resp)
        return {"choices": [{"message": {"content": "local ok"}}]}

    monkeypatch.setattr(router, "_call", fake_call)

    result = await router.chat({"messages": []})
    assert result["choices"][0]["message"]["content"] == "local ok"
    assert calls == [cfg.cloud_base_url, cfg.local_base_url]
    assert router.cloud_healthy is False