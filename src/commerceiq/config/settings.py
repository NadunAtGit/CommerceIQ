"""Read settings from environment variables and the .env file."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Values that differ between computers. Defaults suit a normal install."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    tesseract_cmd: str = "tesseract"
    qdrant_url: str = "http://localhost:6333"

    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"

    app_env: str = "development"
    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr = SecretStr("")
    langsmith_agent_id: str = "commerceiq"
    langsmith_endpoint: str = "https://api.smith.langchain.com"

    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    postgres_user: str = "commerceiq"
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = "shopsphere"

    postgres_reader_user: str = "commerceiq_reader"
    postgres_reader_password: SecretStr = SecretStr("")
    groq_router_model: str = "openai/gpt-oss-20b"

    redis_url: str = "redis://127.0.0.1:6379/0"

    groq_judge_model: str = "qwen/qwen3.8-27b"

    postgres_login_user: str = "commerceiq_login"
    postgres_login_password: SecretStr = SecretStr("")
    demo_password: SecretStr = SecretStr("")  # for all invented customers
