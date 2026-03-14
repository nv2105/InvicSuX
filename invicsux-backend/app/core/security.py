from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
ALGORITHM = 'HS256'


class InvalidPasswordError(ValueError):
    pass


class InvalidLoginIdError(ValueError):
    pass


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def validate_password_strength(password: str) -> None:
    if len(password) < 8:
        raise InvalidPasswordError('Password must be at least 8 characters long.')
    if password.lower() == password:
        raise InvalidPasswordError('Password must include at least one uppercase letter.')
    if password.upper() == password:
        raise InvalidPasswordError('Password must include at least one lowercase letter.')
    if password.isalnum():
        raise InvalidPasswordError('Password must include at least one special character.')


def validate_login_id(login_id: str) -> None:
    normalized = login_id.strip()
    if not 6 <= len(normalized) <= 12:
        raise InvalidLoginIdError('Login ID must be between 6 and 12 characters.')
    if not normalized.replace('_', '').replace('-', '').isalnum():
        raise InvalidLoginIdError('Login ID can contain letters, numbers, hyphens, and underscores only.')


def create_access_token(subject: str, extra_claims: dict[str, Any] | None = None) -> tuple[str, datetime]:
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {'sub': subject, 'type': 'access', 'exp': expires_at}
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), expires_at


def create_refresh_token(subject: str, jti: str) -> tuple[str, datetime]:
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    payload = {'sub': subject, 'type': 'refresh', 'jti': jti, 'exp': expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), expires_at


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])


def safe_decode_token(token: str) -> dict[str, Any] | None:
    try:
        return decode_token(token)
    except JWTError:
        return None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def generate_otp() -> str:
    return f'{secrets.randbelow(1_000_000):06d}'


def hash_otp(otp: str) -> str:
    return hashlib.sha256(otp.encode('utf-8')).hexdigest()
