from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApiTennisProviderSettings(BaseSettings):
    tennis_api_key: str = Field(min_length=1)
    tennis_api_base_url: str = "https://api.api-tennis.com/tennis/"
    tennis_api_timeout_seconds: float = Field(default=30.0, gt=0)
    tennis_api_max_retries: int = Field(default=2, ge=0)
    tennis_api_backoff_seconds: float = Field(default=1.0, ge=0)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def normalized_base_url(self) -> str:
        base = self.tennis_api_base_url.strip()
        if not base.endswith("/"):
            base += "/"
        return base


@lru_cache
def get_api_tennis_provider_settings() -> ApiTennisProviderSettings:
    return ApiTennisProviderSettings()
