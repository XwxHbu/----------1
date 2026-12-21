"""工具注册表"""
from .pesticide_price import PESTICIDE_PRICE_SCHEMA, get_pesticide_price
from .weather import WEATHER_SCHEMA, get_weather

TOOL_SCHEMAS = [PESTICIDE_PRICE_SCHEMA, WEATHER_SCHEMA]

TOOL_REGISTRY = {
    "get_pesticide_price": get_pesticide_price,
    "get_weather": get_weather,
}