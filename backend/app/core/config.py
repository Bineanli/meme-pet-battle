from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Meme Pet Battle API"
    debug: bool = False

    database_url: str = "sqlite:///./data/app.db"

    uploads_dir: Path = Path("uploads")
    max_upload_mb: int = 10

    # 视觉鉴定：mock | openai | dashscope
    vision_provider: str = "mock"
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_vision_model: str = "gpt-4o-mini"
    dashscope_api_key: str | None = None
    dashscope_vision_model: str = "qwen-vl-max"
    meme_style: str = "MILD"


@lru_cache
def get_settings() -> Settings:
    return Settings()
