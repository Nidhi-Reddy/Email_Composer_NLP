"""Bearer-token authentication dependency for every API route.

APP_ENV=production requires API_TOKEN (enforced by Settings.validate). In
development with no token configured the API is open; startup logs say so."""
from typing import Optional

from fastapi import Header, HTTPException, status

from app.auth import token_ok
from app.config import settings


def require_auth(authorization: Optional[str] = Header(default=None),
                 x_api_key: Optional[str] = Header(default=None)) -> None:
    provided = x_api_key
    if authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()
    if not token_ok(provided, settings.API_TOKEN):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid API token",
                            headers={"WWW-Authenticate": "Bearer"})
