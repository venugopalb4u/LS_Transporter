import re

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    db_schema: str = "lsport"
    jwt_secret: str
    token_minutes: int = 43200  # 30 days: village customers should not have to sign in again and again
    cors_origins: str = "http://localhost:5210"
    # Set true only behind a reverse proxy you control, which sets X-Forwarded-For
    trust_proxy: bool = False
    # An owner whose unpaid service charge reaches this (rupees) cannot accept new jobs
    dues_limit: int = 1000
    # Road distance (OSRM) and place search (Nominatim). The public servers are for trying out, not for heavy use.
    # Empty routing_url: straight line distance. Empty geocoder_url: no search, the map and saved places still work.
    routing_url: str = "https://router.project-osrm.org"
    geocoder_url: str = "https://nominatim.openstreetmap.org"
    # WhatsApp Cloud API (Meta). Left empty, messages wait in Office > Messages (docs/WHATSAPP.md)
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""
    whatsapp_api_version: str = "v21.0"
    # development (the default) or production. Production refuses a weak secret and hides the API pages.
    env: str = "development"

    @field_validator("database_url")
    @classmethod
    def _driver(cls, url: str) -> str:
        """Accepts the address as Neon shows it: names the driver, and uses the direct host, because
        Neon's pooled host refuses the search_path setting that puts the tables in db_schema."""
        url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)
        return re.sub(r"-pooler(?=\.[^/@]*neon\.tech)", "", url)

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


settings = Settings()
if settings.is_production and len(settings.jwt_secret) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters in production")
