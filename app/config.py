import os
import json

from dotenv import load_dotenv


BACKEND_ROOT = os.path.dirname(os.path.dirname(__file__))
ENV_FILE = os.path.join(BACKEND_ROOT, ".env")
load_dotenv(ENV_FILE)


def _database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./test.db")

# Try to use pydantic BaseSettings when available; otherwise fall back to
# a lightweight settings object so Alembic and scripts can import `settings`.
try:
    # pydantic v2 moved BaseSettings to pydantic-settings package
    from pydantic_settings import BaseSettings

    class Settings(BaseSettings):
        DATABASE_URL: str = _database_url()
        CORS_ORIGINS: list[str] = ["*"]
        SECRET_KEY: str = os.getenv("SECRET_KEY", "CHANGE_ME_TO_A_RANDOM_SECRET")
        ALGORITHM: str = "HS256"
        ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
        REFRESH_TOKEN_EXPIRE_DAYS: int = 7

        # Email (SMTP) settings
        SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
        SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
        SMTP_USER: str = os.getenv("SMTP_USER", "")
        SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
        SMTP_FROM: str = os.getenv("SMTP_FROM", "")

        # Google OAuth settings
        GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
        GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
        GOOGLE_REDIRECT_URI: str = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
        FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
        
        # Google Calendar/Meet settings
        GOOGLE_CALENDAR_REDIRECT_URI: str = os.getenv("GOOGLE_CALENDAR_REDIRECT_URI", "http://localhost:8000/api/v1/google-calendar/oauth/callback")
        GOOGLE_SERVICE_ACCOUNT_FILE: str = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
        GOOGLE_CALENDAR_ID: str = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        GOOGLE_MEET_ENABLED: bool = os.getenv("GOOGLE_MEET_ENABLED", "true").lower() == "true"
        GOOGLE_CALENDAR_TOKEN_FILE: str = os.getenv("GOOGLE_CALENDAR_TOKEN_FILE", "google_calendar_token.json")

        class Config:
            env_file = ".env"

    settings = Settings()
except Exception:
    # lightweight fallback for environments where pydantic-settings is missing
    def _parse_cors(val: str):
        try:
            return json.loads(val)
        except Exception:
            return ["*"]

    class SimpleSettings:
        DATABASE_URL = _database_url()
        CORS_ORIGINS = _parse_cors(os.getenv("CORS_ORIGINS", '["*"]'))
        SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE_ME_TO_A_RANDOM_SECRET")
        ALGORITHM = os.getenv("ALGORITHM", "HS256")
        ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
        REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
        SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
        SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
        SMTP_USER = os.getenv("SMTP_USER", "")
        SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
        SMTP_FROM = os.getenv("SMTP_FROM", "")
        GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
        GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
        GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
        FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
        GOOGLE_CALENDAR_REDIRECT_URI = os.getenv("GOOGLE_CALENDAR_REDIRECT_URI", "http://localhost:8000/api/v1/google-calendar/oauth/callback")
        GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
        GOOGLE_CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        GOOGLE_MEET_ENABLED = os.getenv("GOOGLE_MEET_ENABLED", "true").lower() == "true"
        GOOGLE_CALENDAR_TOKEN_FILE = os.getenv("GOOGLE_CALENDAR_TOKEN_FILE", "google_calendar_token.json")
        GOOGLE_MEET_ENABLED = os.getenv("GOOGLE_MEET_ENABLED", "true").lower() == "true"

    settings = SimpleSettings()
