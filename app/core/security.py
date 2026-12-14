import hashlib
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from fastapi import HTTPException, status
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.enum import AccountRole, TokenType
from app.domain.auth.schema import TokenPayload

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def hash_token(token: str) -> str:
    """Return a deterministic SHA-256 hex digest for storing refresh tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: UUID,
    role: AccountRole,
    company_code: str | None = None,
    permissions: list[str] | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    exp = now + expires_delta
    payload = {
        "sub": str(subject),
        "role": role.value,
        "company_code": company_code,
        "permissions": permissions or [],
        "type": TokenType.ACCESS.value,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def create_refresh_token(subject: UUID, role: AccountRole, company_code: str | None = None) -> tuple[str, datetime]:
    """Create a signed JWT refresh token and return (token, expires_at)."""
    now = datetime.now(timezone.utc)
    exp = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(subject),
        "role": role.value,
        "company_code": company_code,
        "type": TokenType.REFRESH.value,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, exp


def decode_token(token: str, expected_type: TokenType | None = None) -> TokenPayload:
    """Decode and validate a JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        raw_payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        payload = TokenPayload(**raw_payload)
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    if expected_type is not None and payload.type != expected_type:
        raise credentials_exception
    return payload
