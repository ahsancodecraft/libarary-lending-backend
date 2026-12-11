import os

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "Library & Book-Lending System API"
    database_url: str = Field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/library_lending",
        )
    )
    jwt_secret_key: str = Field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60


settings = Settings()