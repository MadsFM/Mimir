from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.users import User
from app.db.session import get_db
from app.security.jwt_tokens import JWTTokenService, TokenValidationError


bearer_scheme = HTTPBearer(auto_error=False)
jwt_service = JWTTokenService(settings.jwt_options)


def get_current_active_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        _raise_unauthorized()

    try:
        claims = jwt_service.decode_access_token(credentials.credentials)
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


def _raise_unauthorized() -> None:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )
