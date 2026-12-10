from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.role.schema import (
    PermissionCreateRequest,
    PermissionResponse,
    PermissionUpdateRequest,
    RoleCreateRequest,
    RoleResponse,
    RoleUpdateRequest,
    RoleWithPermissionsResponse,
)
from app.repositories.role_repository import PermissionRepository, RoleRepository
from app.services.role_service import PermissionService, RoleService

router = APIRouter(prefix="/api/v1/roles", tags=["roles"])
permissions_router = APIRouter(prefix="/api/v1/permissions", tags=["permissions"])


def get_role_service(db: AsyncSession = Depends(get_db)) -> RoleService:
    return RoleService(RoleRepository(db), PermissionRepository(db))


def get_permission_service(db: AsyncSession = Depends(get_db)) -> PermissionService:
    return PermissionService(PermissionRepository(db))


@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    payload: RoleCreateRequest,
    service: RoleService = Depends(get_role_service),
) -> RoleResponse:
    return await service.create_role(payload)


@router.get("", response_model=list[RoleResponse])
async def list_roles(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    service: RoleService = Depends(get_role_service),
) -> list[RoleResponse]:
    return await service.list_all(skip=skip, limit=limit)


@router.get("/{role_id}", response_model=RoleWithPermissionsResponse)
async def get_role(
    role_id: UUID,
    service: RoleService = Depends(get_role_service),
) -> RoleWithPermissionsResponse:
    return await service.get_role_with_permissions(role_id)


@router.patch("/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: UUID,
    payload: RoleUpdateRequest,
    service: RoleService = Depends(get_role_service),
) -> RoleResponse:
    return await service.update_role(role_id, payload)


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: UUID,
    service: RoleService = Depends(get_role_service),
) -> None:
    await service.delete_role(role_id)


@router.post("/{role_id}/permissions", response_model=RoleWithPermissionsResponse)
async def assign_role_permissions(
    role_id: UUID,
    permission_ids: list[UUID] = Body(..., embed=True, min_length=1),
    service: RoleService = Depends(get_role_service),
) -> RoleWithPermissionsResponse:
    return await service.assign_permissions(role_id, permission_ids)


@router.delete("/{role_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_role_permission(
    role_id: UUID,
    permission_id: UUID,
    service: RoleService = Depends(get_role_service),
) -> None:
    await service.remove_permission(role_id, permission_id)


@permissions_router.post("", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    payload: PermissionCreateRequest,
    service: PermissionService = Depends(get_permission_service),
) -> PermissionResponse:
    return await service.create_permission(payload)


@permissions_router.get("", response_model=list[PermissionResponse])
async def list_permissions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    service: PermissionService = Depends(get_permission_service),
) -> list[PermissionResponse]:
    return await service.list_all(skip=skip, limit=limit)


@permissions_router.get("/{permission_id}", response_model=PermissionResponse)
async def get_permission(
    permission_id: UUID,
    service: PermissionService = Depends(get_permission_service),
) -> PermissionResponse:
    return await service.get_or_404(permission_id)


@permissions_router.patch("/{permission_id}", response_model=PermissionResponse)
async def update_permission(
    permission_id: UUID,
    payload: PermissionUpdateRequest,
    service: PermissionService = Depends(get_permission_service),
) -> PermissionResponse:
    return await service.update_permission(permission_id, payload)


@permissions_router.delete("/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission(
    permission_id: UUID,
    service: PermissionService = Depends(get_permission_service),
) -> None:
    await service.delete_permission(permission_id)
