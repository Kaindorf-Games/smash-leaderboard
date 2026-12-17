import os
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    """Every setting can come from an env var (ADMIN_PASSWORD) or from a file named
    by <NAME>_FILE (ADMIN_PASSWORD_FILE=/run/secrets/admin_password), e.g. a Docker secret."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://smash:smash@localhost:5432/smash"
    # Overrides the password in database_url, so the URL itself holds no secret.
    database_password: str | None = None
    admin_password: str = "admin"
    cors_origins: str = "http://localhost:3000"
    max_players: int = 32
    # Built Nuxt app (nuxi generate) to serve under /. Set in the Docker image.
    frontend_dir: str | None = None

    @model_validator(mode="after")
    def _apply_database_password(self) -> "Settings":
        if self.database_password is not None:
            url = make_url(self.database_url).set(password=self.database_password)
            self.database_url = url.render_as_string(hide_password=False)
        return self


def _from_files() -> dict[str, str]:
    values = {}
    for name in Settings.model_fields:
        path = os.environ.get(f"{name.upper()}_FILE")
        if not path:
            continue
        if os.environ.get(name.upper()):
            raise RuntimeError(f"Set either {name.upper()} or {name.upper()}_FILE, not both")
        try:
            values[name] = Path(path).read_text(encoding="utf-8").strip()
        except OSError as e:
            raise RuntimeError(f"Cannot read {name.upper()}_FILE ({path}): {e.strerror}") from e
    return values


settings = Settings(**_from_files())
