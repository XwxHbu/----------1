"""查农资价格工具"""
"""查农资价格工具"""
from pydantic import BaseModel, Field


class PesticidePriceArgs(BaseModel):
    pesticide_name: str = Field(..., description="农药名称，如'代森锰锌'")
    region: str = Field(default="本地", description="地区，用于查询当地参考价")


PESTICIDE_PRICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_pesticide_price",
        "description": "查询农药的参考价格。当用户询问某种药多少钱、价格、贵不贵时调用。",
        "parameters": PesticidePriceArgs.model_json_schema(),
    },
}

PRICE_TABLE = {
    "代森锰锌": {"price": "15-20元/袋", "note": "常见保护性杀菌剂"},
    "嘧菌酯": {"price": "25-35元/瓶", "note": "广谱杀菌剂"},
    "甲霜灵": {"price": "18-28元/袋", "note": "针对霜霉病、晚疫病"},
}


async def get_pesticide_price(pesticide_name: str, region: str = "本地") -> dict:
    info = PRICE_TABLE.get(pesticide_name)
    if not info:
        return {"found": False, "message": f"未找到{pesticide_name}的参考价格"}
    return {"found": True, "pesticide": pesticide_name, "region": region, **info}