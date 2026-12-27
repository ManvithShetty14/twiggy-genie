from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=API_DIR / ".env", extra="ignore")
    database_url: str
    gemini_api_key: str
    jwt_secret: str


settings = Settings()