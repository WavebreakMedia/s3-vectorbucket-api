from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

    aws_region: str

    # Defaults for vector operations (can be overridden per request)
    vector_bucket_name: str | None = None
    vector_index_name: str | None = None

    enforce_dimension: bool = True
    index_dimension: int = 0  # 0 = no check

    @property
    def index_name(self) -> str | None:
        """Alias for vector_index_name for backward compatibility."""
        return self.vector_index_name


settings = Settings()
