from pathlib import Path

from pydantic_settings import BaseSettings

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/contract_risk"
    groq_api_key: str | None = None

    class Config:
        env_file = str(ENV_PATH)


settings = Settings()
