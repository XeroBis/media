"""Environment-backed settings shared by backend infrastructure."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    require_auth: bool
    cors_origins: tuple[str, ...]
    # TMDB API Read Access Token (v4), sent as a Bearer header. Empty = film
    # and series search unavailable.
    tmdb_read_access_token: str

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            database_url=os.getenv(
                "DATABASE_URL",
                "postgresql://media:media@localhost:5435/media",
            ),
            require_auth=os.getenv("REQUIRE_AUTH", "true").lower() == "true",
            cors_origins=tuple(
                origin.strip()
                for origin in os.getenv("CORS_ORIGINS", "http://localhost:4500").split(
                    ","
                )
                if origin.strip()
            ),
            tmdb_read_access_token=os.getenv("TMDB_READ_ACCESS_TOKEN", ""),
        )


settings = Settings.from_env()
