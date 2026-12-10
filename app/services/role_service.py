from uuid import UUID

from fastapi import HTTPException, status

from app.domain.role.model import Permission, Role
from app.domain.role.schema import (
    PermissionCreateRequest,
    PermissionUpdateRequest,
    RoleCreateRequest,
    RoleUpdateRequest,
)
from app.repositories.role_repository import PermissionRepository, RoleRepository
from app.services.base.base_service import BaseService


class RoleService(BaseService[Role, RoleRepository]):
    """Business logic for roles and role-permission assignments."""

    def __init__(self, repo: RoleRepository, permission_repo: PermissionRepository) -> None:
        super().__init__(repo, entity_name="Role")
        self.permission_repo = permission_repo

    async def create_role(self, payload: RoleCreateRequest) -> Role:
        existing = await self.repo.get_by_name(payload.name)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Role '{payload.name}' already exists.",
            )
        role = Role(**payload.model_dump())
        return await self.repo.create(role)

    async def get_role_with_permissions(self, role_id: UUID) -> Role:
        role = await self.repo.get_with_permissions(role_id)
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found.",
            )
        return role

    async def update_role(self, role_id: UUID, payload: RoleUpdateRequest) -> Role:
        role = await self.get_or_404(role_id)
        data = payload.model_dump(exclude_unset=True)
        if "name" in data and data["name"] != role.name:
            existing = await self.repo.get_by_name(data["name"])
            if existing is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Role '{data['name']}' already exists.",
                )
        return await self.repo.update(role, data)

    async def delete_role(self, role_id: UUID) -> None:
        role = await self.get_or_404(role_id)
        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="System roles cannot be deleted.",
            )
        await self.repo.delete(role)

    async def assign_permissions(self, role_id: UUID, permission_ids: list[UUID]) -> Role:
        await self.get_or_404(role_id)
        found = await self.permission_repo.get_by_ids(permission_ids)
        found_ids = {p.id for p in found}
        missing = [str(pid) for pid in permission_ids if pid not in found_ids]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Permissions not found: {', '.join(missing)}",
            )
        await self.repo.assign_permissions(role_id, permission_ids)
        return await self.get_role_with_permissions(role_id)

    async def remove_permission(self, role_id: UUID, permission_id: UUID) -> None:
        await self.get_or_404(role_id)
        removed = await self.repo.revoke_permission(role_id, permission_id)
        if not removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permission is not assigned to this role.",
            )


class PermissionService(BaseService[Permission, PermissionRepository]):
    """Business logic for permissions."""

    def __init__(self, repo: PermissionRepository) -> None:
        super().__init__(repo, entity_name="Permission")

    async def create_permission(self, payload: PermissionCreateRequest) -> Permission:
        existing = await self.repo.get_by_code(payload.code)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Permission '{payload.code}' already exists.",
            )
        permission = Permission(**payload.model_dump())
        return await self.repo.create(permission)

    async def update_permission(self, permission_id: UUID, payload: PermissionUpdateRequest) -> Permission:
        permission = await self.get_or_404(permission_id)
        data = payload.model_dump(exclude_unset=True)
        if "code" in data and data["code"] != permission.code:
            existing = await self.repo.get_by_code(data["code"])
            if existing is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Permission '{data['code']}' already exists.",
                )
        return await self.repo.update(permission, data)

    async def delete_permission(self, permission_id: UUID) -> None:
        permission = await self.get_or_404(permission_id)
        await self.repo.delete(permission)
