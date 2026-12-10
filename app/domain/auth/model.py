import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.enum import AccountRole, AccountStatus


class AuthAccount(Base):
    """Primary authentication account record."""

    __tablename__ = "auth_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    email = Column(String(191), nullable=True, unique=True, index=True)
    username = Column(String(50), nullable=True, unique=True, index=True)
    phone_number = Column(String(20), nullable=True, unique=True, index=True)

    password = Column(String(255), nullable=False)

    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="SET NULL"), nullable=True, index=True)
    role = Column(
        Enum(AccountRole, name="account_role", native_enum=False, length=32),
        default=AccountRole.USER,
        server_default=text("'user'"),
        nullable=False,
    )
    status = Column(
        Enum(AccountStatus, name="account_status", native_enum=False, length=32),
        default=AccountStatus.PENDING_VERIFICATION,
        server_default=text("'pending_verification'"),
        nullable=False,
    )
    company_code = Column(String(64), nullable=True, index=True)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)
    is_verified = Column(Boolean, default=False, server_default=text("false"), nullable=False)

    otp_code_hash = Column(String(255), nullable=True)
    otp_expires_at = Column(DateTime(timezone=True), nullable=True)

    failed_login_attempts = Column(Integer, default=0, server_default=text("0"), nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    password_changed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    role_obj = relationship("Role", back_populates="accounts", lazy="selectin")
    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="account",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    __table_args__ = (Index("ix_auth_accounts_status_active", "status", "is_active"),)


class RefreshToken(Base):
    """Persisted refresh token for session tracking, rotation, and revocation."""

    __tablename__ = "refresh_tokens"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("auth_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(255), nullable=False, unique=True, index=True)

    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user_agent = Column(String(512), nullable=True)
    ip_address = Column(String(45), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    account = relationship("AuthAccount", back_populates="refresh_tokens")


class PlanRegistration(Base):
    """Pre-registration plan & EmailJS OTP verification before creating an AuthAccount."""

    __tablename__ = "plan_registrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    email = Column(String(191), nullable=False, unique=True, index=True)
    plan_name = Column(String(64), default="standard", server_default=text("'standard'"), nullable=False)

    otp_code_hash = Column(String(255), nullable=True)
    otp_expires_at = Column(DateTime(timezone=True), nullable=True)

    company_code = Column(String(64), nullable=True, unique=True, index=True)
    is_verified = Column(Boolean, default=False, server_default=text("false"), nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
