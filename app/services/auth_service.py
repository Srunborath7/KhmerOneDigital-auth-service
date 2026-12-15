import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.email import send_company_code_email, send_otp_email
from app.core.enum import AccountRole, AccountStatus, TokenType
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.domain.auth.model import AuthAccount, PlanRegistration, RefreshToken
from app.domain.auth.schema import (
    AuthAccountUpdateRequest,
    AuthLoginRequest,
    AuthRegisterRequest,
    PasswordChangeRequest,
    PlanRegisterRequest,
    PlanRegisterResponse,
    TokenResponse,
    VerifyOtpRequest,
)
from app.repositories.auth_repository import (
    AuthRepository,
    PlanRegistrationRepository,
    RefreshTokenRepository,
)
from app.repositories.role_repository import RoleRepository
from app.services.base.base_service import BaseService


class AuthService(BaseService[AuthAccount, AuthRepository]):
    """Business logic for authentication, tokens, and auth accounts."""

    def __init__(
        self,
        repo: AuthRepository,
        token_repo: RefreshTokenRepository,
        role_repo: RoleRepository,
        plan_repo: PlanRegistrationRepository,
    ) -> None:
        super().__init__(repo, entity_name="Account")
        self.token_repo = token_repo
        self.role_repo = role_repo
        self.plan_repo = plan_repo

    async def _get_account_permissions(self, account: AuthAccount) -> list[str]:
        if account.role_id is None:
            return []
        role_obj = await self.role_repo.get_with_permissions(account.role_id)
        if role_obj is None or not role_obj.is_active:
            return []
        return sorted(
            {
                rp.permission.code
                for rp in role_obj.role_permissions
                if rp.permission is not None
            }
        )

    async def _issue_token_pair(
        self,
        account: AuthAccount,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        permissions = await self._get_account_permissions(account)
        access_token, expires_in = create_access_token(
            account.id,
            account.role,
            account.company_code,
            permissions=permissions,
        )
        refresh_token, refresh_expires_at = create_refresh_token(account.id, account.role, account.company_code)

        await self.token_repo.create(
            RefreshToken(
                account_id=account.id,
                token_hash=hash_token(refresh_token),
                expires_at=refresh_expires_at,
                user_agent=user_agent,
                ip_address=ip_address,
            )
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
        )

    @staticmethod
    def _generate_six_digit_code() -> str:
        return f"{secrets.randbelow(900000) + 100000}"

    async def _generate_unique_company_code(self) -> str:
        for _ in range(10):
            code = self._generate_six_digit_code()
            if (
                await self.plan_repo.get_by_company_code(code) is None
                and await self.repo.get_by_company_code(code) is None
            ):
                return code
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate a unique company code.",
        )

    async def plan_register(self, payload: PlanRegisterRequest) -> PlanRegisterResponse:
        normalized_email = payload.email.strip().lower()
        if await self.repo.get_by_email(normalized_email) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

        otp_code = self._generate_six_digit_code()
        otp_expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        existing_plan = await self.plan_repo.get_by_email(normalized_email)
        if existing_plan is not None:
            if existing_plan.is_verified and existing_plan.company_code:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Plan for this email is already verified. Use your company_code to register.",
                )
            await self.plan_repo.update(
                existing_plan,
                {
                    "plan_name": payload.plan_name,
                    "otp_code_hash": hash_token(otp_code),
                    "otp_expires_at": otp_expires_at,
                },
            )
        else:
            await self.plan_repo.create(
                PlanRegistration(
                    email=normalized_email,
                    plan_name=payload.plan_name,
                    otp_code_hash=hash_token(otp_code),
                    otp_expires_at=otp_expires_at,
                )
            )

        await send_otp_email(normalized_email, otp_code)
        return PlanRegisterResponse(
            message="OTP sent to your email.",
            email=normalized_email,
            plan_name=payload.plan_name,
        )

    async def verify_otp(self, payload: VerifyOtpRequest) -> PlanRegistration:
        plan = await self.plan_repo.get_by_email(payload.email)
        if plan is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan registration not found.")
        if plan.is_verified and plan.company_code:
            return plan

        now = datetime.now(timezone.utc)
        if not plan.otp_code_hash or not plan.otp_expires_at or plan.otp_expires_at <= now:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired or was not generated.")
        if hash_token(payload.otp_code) != plan.otp_code_hash:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP code.")

        company_code = plan.company_code or await self._generate_unique_company_code()
        updated_plan = await self.plan_repo.update(
            plan,
            {
                "is_verified": True,
                "verified_at": now,
                "company_code": company_code,
                "otp_code_hash": None,
                "otp_expires_at": None,
            },
        )
        await send_company_code_email(updated_plan.email, company_code, updated_plan.plan_name)
        return updated_plan

    async def resend_otp(self, email: str) -> None:
        plan = await self.plan_repo.get_by_email(email)
        if plan is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan registration not found.")
        if plan.is_verified:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Plan email is already verified.")

        otp_code = self._generate_six_digit_code()
        otp_expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
        await self.plan_repo.update(
            plan,
            {
                "otp_code_hash": hash_token(otp_code),
                "otp_expires_at": otp_expires_at,
            },
        )
        await send_otp_email(plan.email, otp_code)

    async def register(self, payload: AuthRegisterRequest) -> AuthAccount:
        normalized_email = payload.email.strip().lower()
        plan = await self.plan_repo.get_by_company_code(payload.company_code)
        if plan is None or not plan.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or unverified company_code.",
            )

        if await self.repo.get_by_email(normalized_email) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")
        if payload.username and await self.repo.get_by_username(payload.username) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")
        if payload.phone_number and await self.repo.get_by_phone(payload.phone_number) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone number is already registered.")

        resolved_role_id = payload.role_id
        resolved_role = AccountRole.USER
        if resolved_role_id is not None:
            role_obj = await self.role_repo.get_by_id(resolved_role_id)
            if role_obj is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found.")
            if role_obj.name in {r.value for r in AccountRole}:
                resolved_role = AccountRole(role_obj.name)
        else:
            role_obj = await self.role_repo.get_by_name(AccountRole.USER.value)
            resolved_role_id = role_obj.id if role_obj else None

        account = AuthAccount(
            email=normalized_email,
            username=payload.username,
            phone_number=payload.phone_number,
            password=hash_password(payload.password),
            role_id=resolved_role_id,
            role=resolved_role,
            status=AccountStatus.ACTIVE,
            company_code=plan.company_code,
            is_active=True,
            is_verified=True,
        )
        return await self.repo.create(account)

    async def login(
        self,
        payload: AuthLoginRequest,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        account = await self.repo.get_by_email(payload.email)
        if account is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        now = datetime.now(timezone.utc)
        if account.locked_until and account.locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account is temporarily locked due to too many failed login attempts.",
            )

        if not verify_password(payload.password, account.password):
            attempts = account.failed_login_attempts + 1
            update_data: dict = {"failed_login_attempts": attempts}
            if attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
                update_data["locked_until"] = now + timedelta(minutes=settings.ACCOUNT_LOCK_MINUTES)
            await self.repo.update(account, update_data)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        if not account.is_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is not verified. Please verify your account first.",
            )

        if not account.is_active or account.status == AccountStatus.SUSPENDED:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive or suspended.")

        account = await self.repo.update(
            account,
            {
                "failed_login_attempts": 0,
                "locked_until": None,
                "last_login_at": now,
            },
        )
        return await self._issue_token_pair(account, user_agent=user_agent, ip_address=ip_address)

    async def refresh_tokens(
        self,
        refresh_token: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        token_payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
        stored = await self.token_repo.get_by_token_hash(hash_token(refresh_token))
        now = datetime.now(timezone.utc)

        if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

        account = await self.repo.get_active_by_id(token_payload.sub)
        if account is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found or inactive.")

        await self.token_repo.revoke_token(stored)
        return await self._issue_token_pair(account, user_agent=user_agent, ip_address=ip_address)

    async def logout(self, refresh_token: str) -> None:
        decode_token(refresh_token, expected_type=TokenType.REFRESH)
        stored = await self.token_repo.get_by_token_hash(hash_token(refresh_token))
        if stored is not None and stored.revoked_at is None:
            await self.token_repo.revoke_token(stored)

    async def change_password(self, account: AuthAccount, payload: PasswordChangeRequest) -> None:
        if not verify_password(payload.current_password, account.password):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")

        await self.repo.update(
            account,
            {
                "password": hash_password(payload.new_password),
                "password_changed_at": datetime.now(timezone.utc),
            },
        )
        await self.token_repo.revoke_all_for_account(account.id)

    async def update_account(self, account_id: UUID, payload: AuthAccountUpdateRequest) -> AuthAccount:
        account = await self.get_or_404(account_id)
        data = payload.model_dump(exclude_unset=True)

        if (
            "username" in data
            and data["username"]
            and data["username"] != account.username
            and await self.repo.get_by_username(data["username"]) is not None
        ):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")

        if (
            "phone_number" in data
            and data["phone_number"]
            and data["phone_number"] != account.phone_number
            and await self.repo.get_by_phone(data["phone_number"]) is not None
        ):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone number is already registered.")

        if "role_id" in data and data["role_id"] is not None:
            role = await self.role_repo.get_by_id(data["role_id"])
            if role is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found.")

        new_password = data.pop("new_password", None)
        if new_password:
            data["password_hash"] = hash_password(new_password)

        return await self.repo.update(account, data)

    async def get_login_history(
        self,
        account_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> list[RefreshToken]:
        await self.get_or_404(account_id)
        return await self.token_repo.get_login_history(account_id, skip=skip, limit=limit)
