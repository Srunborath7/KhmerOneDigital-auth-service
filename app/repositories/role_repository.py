from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.role.model import Permission, Role, RolePermission
from app.repositories.base.base_repository import BaseRepository


class RoleRepository(BaseRepository[Role]):
    """Repository for Role and RolePermission persistence."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Role, db)

    async def get_by_name(self, name: str) -> Role | None:
        result = await self.db.execute(select(Role).where(Role.name == name))
        return result.scalar_one_or_none()

    async def get_with_permissions(self, role_id: UUID) -> Role | None:
        stmt = (
            select(Role)
            .options(selectinload(Role.role_permissions).selectinload(RolePermission.permission))
            .where(Role.id == role_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def assign_permissions(self, role_id: UUID, permission_ids: list[UUID]) -> None:
        existing_stmt = select(RolePermission.permission_id).where(
            RolePermission.role_id == role_id,
            RolePermission.permission_id.in_(permission_ids),
        )
        existing_result = await self.db.execute(existing_stmt)
        existing_ids = set(existing_result.scalars().all())

        new_mappings = [
            RolePermission(role_id=role_id, permission_id=pid)
            for pid in dict.fromkeys(permission_ids)
            if pid not in existing_ids
        ]
        if new_mappings:
            self.db.add_all(new_mappings)
            await self.db.commit()

    async def revoke_permission(self, role_id: UUID, permission_id: UUID) -> bool:
        stmt = delete(RolePermission).where(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id,
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return (result.rowcount or 0) > 0


class PermissionRepository(BaseRepository[Permission]):
    """Repository for Permission persistence."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Permission, db)

    async def get_by_code(self, code: str) -> Permission | None:
        result = await self.db.execute(select(Permission).where(Permission.code == code))
        return result.scalar_one_or_none()

    async def get_by_ids(self, permission_ids: list[UUID]) -> list[Permission]:
        if not permission_ids:
            return []
        result = await self.db.execute(select(Permission).where(Permission.id.in_(permission_ids)))
        return list(result.scalars().all())
