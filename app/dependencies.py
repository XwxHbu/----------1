"""依赖注入：全局单例 router，避免每次请求重建状态"""
from functools import lru_cache
from app.config import settings, Settings
from app.core.router import LLMRouter


@lru_cache
def get_settings() -> Settings:
    return settings


@lru_cache
def get_router() -> LLMRouter:
    return LLMRouter(get_settings())