from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache
import secrets
from typing import Any

import jwt
from jwt import InvalidTokenError

from app.core.config import settings
from app.core.jwt_options import JwtOptions


class TokenValidationError(Exception):
    pass


class JWTTokenService:
    def __init__(self, options: JwtOptions) -> None:
        self._options = options

    def create_access_token(
        self,
        subject: str,
        extra_claims: dict[str, Any] | None = None,
    ) -> tuple[str, datetime]:
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=self._options.access_token_ttl_minutes)

        payload = {
            "sub": subject,
            "iss": self._options.issuer,
            "aud": self._options.audience,
            "iat": int(now.timestamp()),
            "nbf": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
            "jti": secrets.token_urlsafe(16),
        }
        if extra_claims:
            reserved_claims = {"sub", "exp", "iss", "aud", "iat", "nbf", "jti"}
            safe_extra_claims = {
                key: value for key, value in extra_claims.items() if key not in reserved_claims
            }
            payload.update(safe_extra_claims)

        token = jwt.encode(
            payload,
            self._options.signing_key,
            algorithm=self._options.algorithm,
        )
        return token, expires_at

    def decode_access_token(self, token: str) -> dict[str, Any]:
        try:
            decoded = jwt.decode(
                token,
                self._options.signing_key,
                algorithms=[self._options.algorithm],
                audience=self._options.audience,
                issuer=self._options.issuer,
                options={
                    "require": ["sub", "iss", "aud", "exp", "iat", "nbf", "jti"],
                },
            )
        except InvalidTokenError as exc:
            raise TokenValidationError("Invalid or expired token") from exc

        return decoded


@lru_cache
def get_jwt_token_service() -> JWTTokenService:
    return JWTTokenService(settings.jwt_options)
