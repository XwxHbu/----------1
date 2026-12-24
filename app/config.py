from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 云端
    cloud_base_url: str = "https://api.moonshot.cn/v1"
    cloud_api_key: str = ""
    cloud_model: str = "kimi-k3.1-pro"
    cloud_vision_model: str = "kimi-k3.1-pro"
    cloud_timeout: float = 60.0

    # 本地
    local_base_url: str = "http://localhost:11434/v1"
    local_model: str = "qwen3.5:4b"
    local_vision_model: str = "qwen3.5:4b"
    local_timeout: float = 60.0

    # 本地 ASR
    local_asr_base: str = "http://127.0.0.1:7861"
    qwen3_asr_model_id: str = "Qwen/Qwen3-ASR-0.6B"

    # 其他
    caiyun_token: str = ""
    database_url: str = "sqlite:///./agri_doctor.db"
    cooldown_seconds: float = 30.0


settings = Settings()