from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.auth.model import AuthAccount, PlanRegistration, RefreshToken
from app.repositories.base.base_repository import BaseRepository


class AuthRepository(BaseRepository[AuthAccount]):
    """Repository for AuthAccount persistence."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(AuthAccount, db)

    async def get_by_email(self, email: str) -> AuthAccount | None:
        stmt = select(AuthAccount).where(
            AuthAccount.email == email.strip().lower(),
            AuthAccount.deleted_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> AuthAccount | None:
        stmt = select(AuthAccount).where(
            AuthAccount.username == username,
            AuthAccount.deleted_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone_number: str) -> AuthAccount | None:
        stmt = select(AuthAccount).where(
            AuthAccount.phone_number == phone_number,
            AuthAccount.deleted_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_company_code(self, company_code: str) -> AuthAccount | None:
        stmt = select(AuthAccount).where(
            AuthAccount.company_code == company_code,
            AuthAccount.deleted_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_by_id(self, account_id: UUID) -> AuthAccount | None:
        stmt = select(AuthAccount).where(
            AuthAccount.id == account_id,
            AuthAccount.deleted_at.is_(None),
            AuthAccount.is_active.is_(True),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    """Repository for RefreshToken persistence."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(RefreshToken, db)

    async def get_by_token_hash(self, token_hash: str) -> RefreshToken | None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        return result.scalar_one_or_none()

    async def revoke_token(self, token: RefreshToken) -> RefreshToken:
        token.revoked_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(token)
        return token

    async def revoke_all_for_account(self, account_id: UUID) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.account_id == account_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def get_login_history(
        self,
        account_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> list[RefreshToken]:
        stmt = (
            select(RefreshToken)
            .where(RefreshToken.account_id == account_id)
            .order_by(RefreshToken.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class PlanRegistrationRepository(BaseRepository[PlanRegistration]):
    """Repository for PlanRegistration persistence."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(PlanRegistration, db)

    async def get_by_email(self, email: str) -> PlanRegistration | None:
        result = await self.db.execute(select(PlanRegistration).where(PlanRegistration.email == email.strip().lower()))
        return result.scalar_one_or_none()

    async def get_by_company_code(self, company_code: str) -> PlanRegistration | None:
        result = await self.db.execute(
            select(PlanRegistration).where(PlanRegistration.company_code == company_code.strip())
        )
        return result.scalar_one_or_none()
