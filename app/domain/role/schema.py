from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PermissionCreateRequest(BaseModel):
    """Payload for creating a permission."""

    code: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_.:-]+$")
    resource: str = Field(min_length=2, max_length=64)
    action: str = Field(min_length=2, max_length=32)
    description: str | None = Field(default=None, max_length=255)


class PermissionUpdateRequest(BaseModel):
    """Partial update payload for a permission."""

    code: str | None = Field(default=None, min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_.:-]+$")
    resource: str | None = Field(default=None, min_length=2, max_length=64)
    action: str | None = Field(default=None, min_length=2, max_length=32)
    description: str | None = Field(default=None, max_length=255)


class PermissionResponse(BaseModel):
    """Public representation of a permission."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    resource: str
    action: str
    description: str | None
    created_at: datetime
    updated_at: datetime


class RoleCreateRequest(BaseModel):
    """Payload for creating a role."""

    name: str = Field(min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9 _.-]+$")
    description: str | None = Field(default=None, max_length=255)
    badge_color: str | None = Field(default="#2563EB", max_length=20, pattern=r"^#[0-9a-fA-F]{6}$")
    is_system: bool = False
    is_active: bool = True


class RoleUpdateRequest(BaseModel):
    """Partial update payload for a role."""

    name: str | None = Field(default=None, min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9 _.-]+$")
    description: str | None = Field(default=None, max_length=255)
    badge_color: str | None = Field(default=None, max_length=20, pattern=r"^#[0-9a-fA-F]{6}$")
    is_active: bool | None = None


class RoleResponse(BaseModel):
    """Public representation of a role."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    badge_color: str | None = None
    is_system: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class RolePermissionAssignRequest(BaseModel):
    """Payload for assigning permissions to a role."""

    role_id: UUID
    permission_ids: list[UUID] = Field(min_length=1)


class RolePermissionResponse(BaseModel):
    """Public representation of a role-permission mapping."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role_id: UUID
    permission_id: UUID
    permission: PermissionResponse | None = None
    created_at: datetime


class RoleWithPermissionsResponse(RoleResponse):
    """Role representation including its assigned permissions."""

    role_permissions: list[RolePermissionResponse] = []
