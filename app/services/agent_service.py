"""智能体编排：Function Calling 工具调用循环"""
import json
from app.core.router import LLMRouter
from app.tools import TOOL_SCHEMAS, TOOL_REGISTRY

SYSTEM_PROMPT = """你是助农问诊智能种植顾问。
根据用户提供的病害信息和问题，给出种植护理建议。
当用户询问农药价格或天气时，调用对应工具获取信息后再回答。
回答要简洁、口语化，适合语音朗读。"""


class AgentService:
    def __init__(self, router: LLMRouter):
        self.router = router

    async def run(self, messages: list[dict]) -> dict:
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
        payload = {
            "model": self.router.cfg.cloud_model,
            "messages": full_messages,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
        }

        result = await self.router.chat(payload, stream=False)
        choice = result["choices"][0]["message"]

        if choice.get("tool_calls"):
            for call in choice["tool_calls"]:
                fn_name = call["function"]["name"]
                args = json.loads(call["function"]["arguments"])
                fn = TOOL_REGISTRY.get(fn_name)
                if fn:
                    tool_result = await fn(**args)
                    full_messages.append(choice)
                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    })

            payload["messages"] = full_messages
            result = await self.router.chat(payload, stream=False)

        return result["choices"][0]["message"]
