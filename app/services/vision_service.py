"""叶片病害识别：调用多模态模型，云端优先、本地 qwen3.5:4b 兜底"""
import base64
from app.core.router import LLMRouter

VISION_PROMPT = """你是农业病害识别专家。根据叶片照片，用简洁中文回答。必须包含以下三项，缺一不可，不要展开思考过程：
病害名称：<一行>
症状：<一行>
用药方案：<一行>"""


class VisionService:
    def __init__(self, router: LLMRouter):
        self.router = router

    async def identify(self, image_bytes: bytes, content_type: str = "image/jpeg") -> dict:
        b64 = base64.b64encode(image_bytes).decode()
        payload = {
            "model": self.router.cfg.cloud_vision_model,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": VISION_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{content_type};base64,{b64}"},
                    },
                ],
            }],
            "max_tokens": 2048,
        }
        result = await self.router.chat(payload, stream=False, vision=True)
        content = result["choices"][0]["message"]["content"]
        return {"description": content}