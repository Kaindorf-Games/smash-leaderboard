from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://smash:smash@localhost:5432/smash"
    admin_password: str = "admin"
    cors_origins: str = "http://localhost:3000"
    max_players: int = 32


settings = Settings()
