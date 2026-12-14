"""
Idempotent seeder: creates Permission rows and default Roles on startup.
Safe to run every time the app starts — skips existing records.
"""

import logging

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.permission import (
    ALL_PERMISSION_CODES,
    DEFAULT_ROLE_SEEDS,
    iter_permission_items,
)
from app.domain.role.model import Permission, Role, RolePermission

logger = logging.getLogger(__name__)


async def seed(session_factory: async_sessionmaker) -> None:
    """Seed permissions and default roles idempotently."""
    async with session_factory() as db:
        await _seed_permissions(db)
        await _seed_roles(db)
    logger.info("Seeder complete.")


async def _seed_permissions(db: AsyncSession) -> None:
    for module, submenu, display_name, codename, resource, action in iter_permission_items():
        description = f"{module} > {submenu}: {display_name}"
        existing = (
            await db.execute(select(Permission).where(Permission.code == codename))
        ).scalars().first()
        if not existing:
            db.add(
                Permission(
                    code=codename,
                    resource=resource,
                    action=action,
                    description=description,
                )
            )
        elif (
            existing.resource != resource
            or existing.action != action
            or existing.description != description
        ):
            existing.resource = resource
            existing.action = action
            existing.description = description

    await db.execute(delete(Permission).where(Permission.code.notin_(ALL_PERMISSION_CODES)))
    await db.commit()


async def _seed_roles(db: AsyncSession) -> None:
    all_perms = (await db.execute(select(Permission))).scalars().all()
    perm_map = {p.code: p.id for p in all_perms}

    for name, cfg in DEFAULT_ROLE_SEEDS.items():
        role = (await db.execute(select(Role).where(Role.name == name))).scalars().first()
        if not role:
            role = Role(
                name=name,
                description=str(cfg["description"]),
                is_system=bool(cfg["is_system"]),
                is_active=True,
            )
            db.add(role)
            await db.flush()

        existing_pids = {
            row[0]
            for row in (
                await db.execute(
                    select(RolePermission.permission_id).where(RolePermission.role_id == role.id)
                )
            ).all()
        }
        for codename in cfg["permissions"]:
            pid = perm_map.get(codename)
            if pid and pid not in existing_pids:
                db.add(RolePermission(role_id=role.id, permission_id=pid))

    await db.commit()
