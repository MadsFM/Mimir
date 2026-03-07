from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps.auth import get_current_active_user
from app.db.models.users import User
from app.db.session import get_db
from app.security.jwt_tokens import get_jwt_token_service
from app.security.passwords import Argon2PasswordHasher, PasswordGenerator, validate_password_policy


router = APIRouter(prefix="/auth", tags=["auth"])

password_hasher = Argon2PasswordHasher()
password_generator = PasswordGenerator()
jwt_service = get_jwt_token_service()


class RegisterRequest(BaseModel):
    email: EmailStr
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("first_name", "last_name")
    @classmethod
    def clean_names(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name fields cannot be empty")
        return cleaned


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class GeneratedPasswordResponse(BaseModel):
    password: str


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    normalized_email = _normalize_email(payload.email)

    existing_user = db.scalar(select(User).where(User.email == normalized_email))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    try:
        validate_password_policy(payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    new_user = User(
        email=normalized_email,
        first_name=payload.first_name,
        last_name=payload.last_name,
        password_hash=password_hasher.hash(payload.password),
        is_active=True,
    )
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        ) from exc
    db.refresh(new_user)

    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        first_name=new_user.first_name,
        last_name=new_user.last_name,
        is_active=new_user.is_active,
        created_at=new_user.created_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    normalized_email = _normalize_email(payload.email)

    user = db.scalar(
        select(User).where(
            User.email == normalized_email,
            User.is_active.is_(True),
        )
    )
    if user is None or not password_hasher.verify(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token, expires_at = jwt_service.create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email},
    )

    return TokenResponse(access_token=access_token, expires_at=expires_at)


@router.get("/password/suggest", response_model=GeneratedPasswordResponse)
def suggest_password(
    length: int = Query(default=16, ge=12, le=128),
) -> GeneratedPasswordResponse:
    return GeneratedPasswordResponse(password=password_generator.generate(length))


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_active_user)) -> UserResponse:
    return _to_user_response(current_user)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        is_active=user.is_active,
        created_at=user.created_at,
    )
