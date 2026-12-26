"""叶片病害识别：只返回三段结构化文本，不返回 reasoning 思考过程"""
import base64
import re
from app.core.router import LLMRouter

VISION_PROMPT = """请识别这张叶片照片的病害，并严格按以下三行输出，每项一行，使用中文冒号，不要解释，不要 Markdown 符号：
病害名称：<内容>
症状：<内容>
用药方案：<内容>"""


def extract_three_fields(text: str) -> str:
    """从 content/reasoning 中提取最终三项，过滤思考过程"""
    if not text:
        return ""
    text = text.replace("\\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[*#>`]+", "", text)

    def grab(label_patterns):
        for lp in label_patterns:
            m = re.search(rf"{lp}\s*[:：]\s*(.+)", text)
            if m:
                val = m.group(1).strip()
                val = re.sub(r"^[<>＜＞\-\s]+", "", val)
                val = re.sub(r"\n.*", "", val).strip()
                if val:
                    return val
        return ""

    disease = grab(["病害名称", "病害", "病名", "识别结果", "诊断结果"])
    symptoms = grab(["症状", "主要症状", "病症", "症状描述"])
    treatment = grab(["用药方案", "方案", "防治方案", "治疗建议", "用药建议", "常用药剂"])

    if disease or symptoms or treatment:
        parts = []
        if disease:
            parts.append(f"病害名称：{disease}")
        if symptoms:
            parts.append(f"症状：{symptoms}")
        if treatment:
            parts.append(f"用药方案：{treatment}")
        return "\n".join(parts)

    # 退而求其次：过滤思考编号行，取最后出现的“病害/症状/方案”附近内容
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    filtered = [
        l for l in lines
        if not re.match(r"^\d+[\.、]\s*(分析|判断|描述|制定|格式化|总结|用户要求|诊断)", l)
        and not re.match(r"^\s*(用户要求|格式化输出|最终输出|输出格式)", l)
    ]
    return "\n".join(filtered[-6:]) if filtered else ""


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
            content = str(
                message.get("reasoning") or message.get("reasoning_content") or ""
            ).strip()

        structured = extract_three_fields(content)
        print(f"[vision] use_cloud={use_cloud} model={model} structured={structured[:300]!r}")
        return {"description": structured or content}