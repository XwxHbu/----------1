"""智能体编排：Function Calling 工具调用循环，最终回答流式"""
import json
from datetime import datetime
from app.core.router import LLMRouter
from app.tools import TOOL_SCHEMAS, TOOL_REGISTRY

SYSTEM_PROMPT = """你是助农问诊智能种植顾问。
根据用户提供的病害信息和问题，给出种植护理建议。
当用户询问农药价格或天气时，调用对应工具获取信息后再回答。
回答要简洁、口语化，适合语音朗读。"""


class AgentService:
    def __init__(self, router: LLMRouter):
        self.router = router

    def _build_system(self) -> dict:
        device_date = datetime.now().strftime("%Y-%m-%d %A")
        return {
            "role": "system",
            "content": (
                f"{SYSTEM_PROMPT}\n"
                f"设备当前日期：{device_date}。"
                "如果工具返回了 date 字段，以工具返回的日期为准；否则使用设备日期。"
                "涉及天气必须调用 get_weather，不要编造。"
            ),
        }

    async def _handle_tools(self, payload: dict, full_messages: list[dict]):
        result = await self.router.chat(payload, stream=False)
        choice = result["choices"][0]["message"]

        if not choice.get("tool_calls"):
            return False, choice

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
        return True, None

    async def run(self, messages: list[dict]) -> dict:
        full_messages = [self._build_system()] + messages
        payload = {
            "model": self.router.cfg.cloud_model,
            "messages": full_messages,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
        }
        called, choice = await self._handle_tools(payload, full_messages)
        if called:
            payload["messages"] = full_messages
            result = await self.router.chat(payload, stream=False)
            return result["choices"][0]["message"]
        return choice

    async def run_stream(self, messages: list[dict]):
        full_messages = [self._build_system()] + messages
        payload = {
            "model": self.router.cfg.cloud_model,
            "messages": full_messages,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
        }
        called, choice = await self._handle_tools(payload, full_messages)

        if called:
            stream_payload = {
                "model": self.router.cfg.cloud_model,
                "messages": full_messages,
                "stream": True,
            }
            async for chunk in self.router.chat_stream(stream_payload):
                yield chunk
            return

        # 没触发工具：首次结果已经是完整回答，逐字吐出，避免二次请求触发 429
        content = (choice or {}).get("content") or ""
        for ch in content:
            yield ch