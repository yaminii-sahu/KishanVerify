import os
import tempfile
from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    PROJECT_NAME: str = "KisanVerify"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./kisanverify.db"

    # Auth & JWT Settings
    SECRET_KEY: str = "kisanverify-dev-only-secret-key-change-in-production-32chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REMEMBER_ME_REFRESH_DAYS: int = 30
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    INVITE_EXPIRE_HOURS: int = 48
    OTP_EXPIRE_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 5
    LOGIN_MAX_FAILURES: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15

    # Cross-domain cookie settings (Vercel frontend + Render backend)
    COOKIE_SAMESITE: str = ""
    COOKIE_SECURE: bool | None = None
    REFRESH_COOKIE_NAME: str = "kv_refresh_token"
    CSRF_COOKIE_NAME: str = "kv_csrf_token"

    # OTP / Notification Providers
    OTP_PROVIDER: str = "auto"  # "console", "smtp", "sms", "auto"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "no-reply@kisanverify.local"
    SMS_PROVIDER: str = ""  # "twilio" or "msg91"
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    MSG91_AUTH_KEY: str = ""
    MSG91_TEMPLATE_ID: str = ""

    # Demo Mode Credentials (synthetic demo accounts only; override via env in prod)
    DEMO_FARMER_PASSWORD: str = "DemoFarmer@2026"
    DEMO_OFFICER_PASSWORD: str = "DemoOfficer@2026"
    DEMO_ADMIN_PASSWORD: str = "DemoAdmin@2026"

    # AI / LLM Settings
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-1.5-flash"

    # Explicit CORS allowlist (never '*' when allow_credentials=True)
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://kishanverify.vercel.app",
        "https://kishan-verify.vercel.app",
        "https://kisanverify.vercel.app",
        "https://kishanverify.onrender.com",
    ]

    @property
    def effective_cookie_samesite(self) -> str:
        if self.COOKIE_SAMESITE:
            return self.COOKIE_SAMESITE.lower()
        return "none" if self.ENVIRONMENT.lower() == "production" else "lax"

    @property
    def effective_cookie_secure(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.effective_cookie_samesite == "none" or self.ENVIRONMENT.lower() == "production"

    @field_validator("DATABASE_URL", mode="before")
    def assemble_database_url(cls, v):
        if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
            if not v or v == "sqlite:///./kisanverify.db":
                temp_dir = tempfile.gettempdir()
                db_path = os.path.join(temp_dir, "kisanverify.db").replace("\\", "/")
                return f"sqlite:///{db_path}"
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip() and i.strip() != "*"]
        if isinstance(v, list):
            return [i.strip() for i in v if isinstance(i, str) and i.strip() and i.strip() != "*"]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
