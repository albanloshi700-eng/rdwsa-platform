from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_env: str = "development"
    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    invitation_pepper: str = ""
    frontend_url: str = "http://localhost:5500"
    cors_origins: str = "http://localhost:5500"
    require_admin_mfa: bool = False
    invitation_expiry_days: int = 7
    email_provider: str = "none"
    email_from: str = "RDWSA <no-reply@example.org>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    resend_api_key: str = ""
    brevo_api_key: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    def validate_for_startup(self) -> None:
        missing = [n.upper() for n in ("database_url", "supabase_url", "supabase_anon_key",
                   "supabase_service_role_key", "invitation_pepper") if not getattr(self, n)]
        if missing:
            raise RuntimeError("Missing environment variables: " + ", ".join(missing))
        if self.is_production:
            if len(self.invitation_pepper) < 32 or self.invitation_pepper == "change-me":
                raise RuntimeError("INVITATION_PEPPER must be a random value of at least 32 characters")
            if "*" in self.cors_origins or not all(o.startswith("https://") for o in self.cors_list):
                raise RuntimeError("CORS_ORIGINS must list explicit https:// origins in production")
            if self.email_provider == "file":
                raise RuntimeError("EMAIL_PROVIDER=file is for development only")


@lru_cache
def get_settings() -> Settings:
    return Settings()
