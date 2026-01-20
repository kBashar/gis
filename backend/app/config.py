
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database settings
    postgres_user: str = "gisuser"
    postgres_password: str = "gispass"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "gisdb"

    # Optional: explicit DATABASE_URL override
    database_url: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    def get_database_url(self) -> str:
        """
        Get the database URL.
        If database_url is set explicitly, use that.
        Otherwise, construct from individual components.
        """
        if self.database_url:
            return self.database_url

        return (
            f"postgresql+psycopg_async://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


# Global settings instance
settings = Settings()
