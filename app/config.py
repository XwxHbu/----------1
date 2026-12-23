"""集中配置：云端优先、本地兜底"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    caiyun_token: str = ""
    # 云端（优先）
    cloud_base_url: str = "https://your-cloud-endpoint/v1"
    cloud_api_key: str = ""
    cloud_model: str = "qwen-vl-plus"
    cloud_vision_model: str = "qwen-vl-plus"
    cloud_timeout: float = 15.0

    # 本地兜底
    local_base_url: str = "http://localhost:11434/v1"
    local_model: str = "qwen2.5:7b"
    local_vision_model: str = "qwen2.5vl:3b"
    local_timeout: float = 60.0

    # 路由策略
    cooldown_seconds: float = 30.0

    # 数据库
    database_url: str = "sqlite:///./agri_doctor.db"

    # 本地 ASR
    local_asr_base: str = "http://localhost:7861"
    qwen3_asr_model_id: str = "Qwen/Qwen3-ASR-0.6B"


settings = Settings()