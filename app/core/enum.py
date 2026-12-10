import enum


class AccountRole(str, enum.Enum):
    """Authorization roles for an auth account."""

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class AccountStatus(str, enum.Enum):
    """Lifecycle states for an auth account."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"


class TokenType(str, enum.Enum):
    """JWT token types."""

    ACCESS = "access"
    REFRESH = "refresh"
