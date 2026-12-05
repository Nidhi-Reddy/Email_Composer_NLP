"""Framework-independent token check (used by app.security)."""
import secrets
from typing import Optional

from app.config import settings


def token_ok(provided: Optional[str], expected: str) -> bool:
    if not expected:
        return settings.APP_ENV != "production"
    if not provided:
        return False
    return secrets.compare_digest(provided.encode(), expected.encode())
