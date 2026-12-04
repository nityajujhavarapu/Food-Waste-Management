from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "FoodLoop API"
    database_url: str = "sqlite:///./food_waste.db"
    secret_key: str = "local-development-key-change-before-deploying"
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    expiry_weight: float = 0.30
    distance_weight: float = 0.25
    quantity_weight: float = 0.20
    category_weight: float = 0.15
    pickup_weight: float = 0.10
    expiry_check_interval_minutes: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
