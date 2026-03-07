from __future__ import annotations

import secrets
import string

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError


MIN_PASSWORD_LENGTH = 12

LOWERCASE_CHARS = string.ascii_lowercase
UPPERCASE_CHARS = string.ascii_uppercase
DIGIT_CHARS = string.digits
SYMBOL_CHARS = "!@#$%^&*()-_=+[]{};:,.?/"
ALLOWED_CHARS = LOWERCASE_CHARS + UPPERCASE_CHARS + DIGIT_CHARS + SYMBOL_CHARS


def validate_password_policy(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long")

    if not any(ch in LOWERCASE_CHARS for ch in password):
        raise ValueError("Password must include at least one lowercase letter")
    if not any(ch in UPPERCASE_CHARS for ch in password):
        raise ValueError("Password must include at least one uppercase letter")
    if not any(ch in DIGIT_CHARS for ch in password):
        raise ValueError("Password must include at least one digit")
    if not any(ch in SYMBOL_CHARS for ch in password):
        raise ValueError("Password must include at least one symbol")


class PasswordGenerator:
    def generate(self, length: int = 16) -> str:
        if length < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Generated password length must be at least {MIN_PASSWORD_LENGTH}")

        # Ensure at least one character from each required class.
        chars = [
            secrets.choice(LOWERCASE_CHARS),
            secrets.choice(UPPERCASE_CHARS),
            secrets.choice(DIGIT_CHARS),
            secrets.choice(SYMBOL_CHARS),
        ]
        chars.extend(secrets.choice(ALLOWED_CHARS) for _ in range(length - len(chars)))
        secrets.SystemRandom().shuffle(chars)
        return "".join(chars)


class Argon2PasswordHasher:
    def __init__(self) -> None:
        # These parameters are deliberately explicit and conservative for API auth.
        self._hasher = PasswordHasher(
            time_cost=3,
            memory_cost=65536,
            parallelism=4,
            hash_len=32,
            salt_len=16,
        )

    def hash(self, password: str) -> str:
        validate_password_policy(password)
        return self._hasher.hash(password)

    def verify(self, password: str, stored_password_hash: str) -> bool:
        try:
            return self._hasher.verify(stored_password_hash, password)
        except (VerifyMismatchError, InvalidHashError):
            return False
