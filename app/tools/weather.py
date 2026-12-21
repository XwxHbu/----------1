"""查天气工具"""
"""查天气工具"""
from pydantic import BaseModel, Field


class WeatherArgs(BaseModel):
    region: str = Field(..., description="地区名称")


WEATHER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询地区天气和湿度。当用户问今天适不适合打药、天气怎么样时调用。",
        "parameters": WeatherArgs.model_json_schema(),
    },
}


async def get_weather(region: str) -> dict:
    return {
        "region": region,
        "weather": "多云",
        "temperature": "22℃",
        "humidity": "65%",
        "advice": "湿度适中，适合喷药，避开正午高温",
    }