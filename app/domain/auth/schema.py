from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.enum import AccountRole, AccountStatus, TokenType


class AuthAccountBase(BaseModel):
    """Shared identity fields for auth account schemas."""

    email: EmailStr | None = None
    username: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    phone_number: str | None = Field(default=None, min_length=7, max_length=20, pattern=r"^\+?[1-9]\d{6,14}$")


class PlanRegisterRequest(BaseModel):
    """Step 1: Register plan with email to receive an OTP."""

    email: EmailStr
    plan_name: str = Field(default="standard", min_length=2, max_length=64)


class PlanRegisterResponse(BaseModel):
    """Step 1 response confirming OTP dispatch."""

    message: str
    email: EmailStr
    plan_name: str


class VerifyOtpRequest(BaseModel):
    """Step 2: Verify OTP sent to email."""

    email: EmailStr
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyOtpResponse(BaseModel):
    """Step 2 response returning generated company_code."""

    model_config = ConfigDict(from_attributes=True)

    email: EmailStr
    plan_name: str
    company_code: str
    is_verified: bool


class ResendOtpRequest(BaseModel):
    """Payload for resending a verification OTP."""

    email: EmailStr


class AuthRegisterRequest(AuthAccountBase):
    """Step 3: Create an auth account using the verified company_code."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    company_code: str = Field(min_length=6, max_length=64)
    role_id: UUID | None = None


class AuthLoginRequest(BaseModel):
    """Payload for authenticating an existing account."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthAccountUpdateRequest(BaseModel):
    """Partial update payload for account profile or administrative fields."""

    username: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    phone_number: str | None = Field(default=None, min_length=7, max_length=20, pattern=r"^\+?[1-9]\d{6,14}$")
    role_id: UUID | None = None
    role: AccountRole | None = None
    status: AccountStatus | None = None
    company_code: str | None = Field(default=None, min_length=2, max_length=64)
    is_active: bool | None = None
    is_verified: bool | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=128)


class PasswordChangeRequest(BaseModel):
    """Payload for changing password while authenticated."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetRequest(BaseModel):
    """Payload to initiate a password reset flow."""

    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    """Payload to complete a password reset with a reset token."""

    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Payload for refreshing or revoking a session token."""

    refresh_token: str = Field(min_length=1)


class AuthAccountResponse(BaseModel):
    """Public representation of an auth account."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr | None
    username: str | None
    phone_number: str | None
    role_id: UUID | None = None
    role: AccountRole
    status: AccountStatus
    company_code: str | None = None
    is_active: bool
    is_verified: bool
    permissions: list[str] = []
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TokenResponse(BaseModel):
    """JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AuthTokenWithAccountResponse(BaseModel):
    """Combined login/register response with tokens and account details."""

    tokens: TokenResponse
    account: AuthAccountResponse


class TokenPayload(BaseModel):
    """Decoded JWT claims."""

    sub: UUID
    role: AccountRole
    company_code: str | None = None
    permissions: list[str] = []
    type: TokenType
    exp: int
    iat: int


class LoginHistoryResponse(BaseModel):
    """Login session history entry (excludes token_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ip_address: str | None
    user_agent: str | None
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
