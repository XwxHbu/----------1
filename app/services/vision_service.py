"""叶片病害识别：云端/本地多模态，兼容 reasoning 字段"""
import base64
import re
from app.core.router import LLMRouter

VISION_PROMPT = """请识别这张叶片照片的病害，并严格按以下三行输出，每项一行，使用中文冒号，不要解释，不要 Markdown 符号：
病害名称：<内容>
症状：<内容>
用药方案：<内容>"""


class VisionService:
    def __init__(self, router: LLMRouter):
        self.router = router

    async def identify(
        self,
        image_bytes: bytes,
        content_type: str = "image/webp",
        use_cloud: bool | None = None,
    ) -> dict:
        b64 = base64.b64encode(image_bytes).decode()
        model = (
            self.router.cfg.cloud_vision_model
            if use_cloud
            else self.router.cfg.local_vision_model
        )
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": VISION_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{content_type};base64,{b64}"},
                        },
                    ],
                }
            ],
            "max_tokens": 1024,
            "temperature": 0.1,
        }

        result = await self.router.chat(
            payload, stream=False, vision=True, use_cloud=use_cloud
        )

        message = result.get("choices", [{}])[0].get("message", {})
        content = message.get("content")
        if isinstance(content, list):
            content = "\n".join(
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in content
            )
        content = str(content or "").strip()

        if not content:
            content = str(message.get("reasoning") or message.get("reasoning_content") or "").strip()

        print(f"[vision] use_cloud={use_cloud} model={model} raw={content[:500]!r}")
        return {"description": content}