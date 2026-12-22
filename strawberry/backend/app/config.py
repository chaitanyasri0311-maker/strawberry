from pydantic_settings import BaseSettings
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "Smart Personalized Product Recommendation System"
    APP_TAGLINE: str = "Not Just Recommendations. Intelligent Shopping That Evolves With You."
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'smart_shop.db').as_posix()}"
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    class Config:
        env_file = ".env"


settings = Settings()
