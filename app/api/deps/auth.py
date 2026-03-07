from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.users import User
from app.db.session import get_db
from app.security.jwt_tokens import JWTTokenService, TokenValidationError


bearer_scheme = HTTPBearer(auto_error=False)
jwt_service = JWTTokenService(settings.jwt_options)

PUBLIC_PATHS = {
    "/health",
    "/auth/register",
    "/auth/login",
    "/auth/password/suggest",
}


def get_current_active_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = _extract_bearer_token(credentials)
    return _authenticate_bearer_token(token, db)


def require_auth_unless_public(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> None:
    if request.method == "OPTIONS":
        return

    if request.url.path in PUBLIC_PATHS:
        return

    token = _extract_bearer_token(credentials)
    _authenticate_bearer_token(token, db)


def _authenticate_bearer_token(token: str, db: Session) -> User:
    try:
        claims = jwt_service.decode_access_token(token)
    except TokenValidationError:
        _raise_unauthorized()

    try:
        user_id = UUID(str(claims["sub"]))
    except (KeyError, ValueError, TypeError):
        _raise_unauthorized()

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        _raise_unauthorized()

    return user


def _extract_bearer_token(credentials: HTTPAuthorizationCredentials | None) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        _raise_unauthorized()

    return credentials.credentials


def _raise_unauthorized() -> None:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )
