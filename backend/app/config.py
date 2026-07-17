from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    bot_token: str = ""
    cors_origins: str = "http://localhost:5173"
    db_path: str = "data/f1live.sqlite3"

    # Upstream API bases come from the environment (.env / .env.example),
    # never hardcoded in source.
    openf1_base: str = ""
    jolpica_base: str = ""

    # OpenF1 auth. Live/real-time data (session_key=latest during a session)
    # now requires an authenticated (paid sponsor) account; historical data
    # stays free. Without creds the live endpoints return 401.
    # Token endpoint lives at the API root (no /v1), so it's configured
    # separately and never hardcoded in source.
    openf1_token_url: str = ""
    openf1_username: str = ""
    openf1_password: str = ""

    use_mock_live: bool = False

    ttl_schedule: int = 21600
    ttl_standings: int = 10800
    ttl_results: int = 10800
    ttl_live: int = 3

    rate_limit_per_min: int = 120

    @property
    def cors_list(self) -> list[str]:
        # Normalize each origin: strip whitespace AND any trailing slash. The
        # browser's Origin header is always scheme://host[:port] with NO trailing
        # slash, so "https://app.netlify.app/" must match "https://app.netlify.app".
        # Without this, a trailing slash makes CORS preflight fail with 400.
        return [
            o.strip().rstrip("/")
            for o in self.cors_origins.split(",")
            if o.strip()
        ]


settings = Settings()
