import secrets

from fastapi import Header, HTTPException, status

from .config import settings


def is_admin(token: str | None) -> bool:
    return bool(token) and secrets.compare_digest(token.encode(), settings.admin_password.encode())


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    if not is_admin(x_admin_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Admin-Login erforderlich")
