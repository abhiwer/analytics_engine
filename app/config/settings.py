from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List, Optional
from pathlib import Path
import os


class Settings(BaseSettings):
    # App settings
    APP_NAME: str = "Stock Historic Data API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False  # Default to False for production safety
    HOST: str = "0.0.0.0"
    PORT: int = 5000

    # Environment setting
    ENVIRONMENT: str = "production"  # development, staging, production

    # Base directory
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent

    # CORS settings - restrictive defaults for production
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: List[str] = ["Content-Type", "Authorization", "X-Requested-With"]

    # PostgreSQL Database settings - NO defaults for sensitive values
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "stock_data"
    DB_USER: Optional[str] = None  # Required via environment variable
    DB_PASSWORD: Optional[str] = None  # Required via environment variable

    @field_validator("DB_USER", "DB_PASSWORD")
    @classmethod
    def validate_required_credentials(cls, v, info):
        if v is None or v == "":
            raise ValueError(
                f"{info.field_name} is required. Set it via environment variable or .env file."
            )
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    # Currency list path
    CURRENCY_LIST_PATH: str = "currency_list/us.csv"

    # Thread pool settings
    MAX_WORKERS: int = 10

    # Redis settings (optional - falls back to in-memory cache if not configured)
    REDIS_HOST: Optional[str] = None
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0

    # Cache settings
    CACHE_TTL_SECONDS: int = 300  # Default cache TTL (5 minutes)
    LIVE_CACHE_TTL_SECONDS: int = 5  # Live data cache TTL (5 seconds)

    # News API settings (optional)
    NEWSAPI_KEY: Optional[str] = None  # Get from https://newsapi.org/
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
