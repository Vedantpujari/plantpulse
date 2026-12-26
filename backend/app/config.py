import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized runtime settings loaded from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "PlantPulse API"
        self.app_version: str = "1.0.0"
        if os.getenv("VERCEL"):
            default_sqlite = "sqlite:////tmp/plantpulse.db"
        else:
            default_sqlite = f"sqlite:///{(BASE_DIR / 'plantpulse.db').as_posix()}"
        self.database_url: str = os.getenv("DATABASE_URL", default_sqlite)
        self.jwt_secret: str = os.getenv(
            "JWT_SECRET", "plantpulse-local-dev-secret-change-in-production-2026"
        )
        self.jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))
        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080",
        )
        self.cors_origins: list[str] = [o.strip() for o in raw_origins.split(",") if o.strip()]
        self.auto_seed_simulated: bool = os.getenv("AUTO_SEED_SIMULATED", "true").lower() in {
            "1",
            "true",
            "yes",
        }
        self.disable_demo_reset: bool = os.getenv("DISABLE_DEMO_RESET", "false").lower() in {
            "1",
            "true",
            "yes",
        }
        self.energy_tariff_inr_per_kwh: float = float(
            os.getenv("ENERGY_TARIFF_INR_PER_KWH", "8.5")
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
