from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "tennis_predictor"
    app_env: str = "development"
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "tennis_predictor"
    db_user: str = "postgres"
    db_password: str = "postgres"
    database_url: str | None = None
    ml_artifacts_path: str = "artifacts"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
