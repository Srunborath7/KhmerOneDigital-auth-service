from typing import Generic, TypeVar
from uuid import UUID

from fastapi import HTTPException, status

from app.repositories.base.base_repository import BaseRepository, ModelT

RepoT = TypeVar("RepoT", bound=BaseRepository)


class BaseService(Generic[ModelT, RepoT]):
    """Generic service layer wrapping a BaseRepository."""

    def __init__(self, repo: RepoT, entity_name: str = "Resource") -> None:
        self.repo = repo
        self.entity_name = entity_name

    async def get_or_404(self, entity_id: UUID) -> ModelT:
        obj = await self.repo.get_by_id(entity_id)
        if obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.entity_name} not found.",
            )
        return obj

    async def list_all(self, skip: int = 0, limit: int = 100) -> list[ModelT]:
        return await self.repo.get_all(skip=skip, limit=limit)
