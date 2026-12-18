from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enum import TokenType
from app.core.security import decode_token
from app.domain.auth.model import AuthAccount
from app.domain.auth.schema import (
    AuthAccountResponse,
    AuthAccountUpdateRequest,
    AuthLoginRequest,
    AuthRegisterRequest,
    LoginHistoryResponse,
    PasswordChangeRequest,
    PlanRegisterRequest,
    PlanRegisterResponse,
    RefreshTokenRequest,
    ResendOtpRequest,
    TokenResponse,
    VerifyOtpRequest,
    VerifyOtpResponse,
)
from app.repositories.auth_repository import (
    AuthRepository,
    PlanRegistrationRepository,
    RefreshTokenRepository,
)
from app.repositories.role_repository import RoleRepository
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
bearer_scheme = HTTPBearer()


def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(
        AuthRepository(db),
        RefreshTokenRepository(db),
        RoleRepository(db),
        PlanRegistrationRepository(db),
    )


async def get_current_account(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> AuthAccount:
    payload = decode_token(credentials.credentials, expected_type=TokenType.ACCESS)
    account = await AuthRepository(db).get_active_by_id(payload.sub)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return account


@router.post("/plan-register", response_model=PlanRegisterResponse, status_code=status.HTTP_201_CREATED)
async def plan_register(
    payload: PlanRegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> PlanRegisterResponse:
    return await service.plan_register(payload)


@router.post("/verify-otp", response_model=VerifyOtpResponse, status_code=status.HTTP_200_OK)
async def verify_otp(
    payload: VerifyOtpRequest,
    service: AuthService = Depends(get_auth_service),
) -> VerifyOtpResponse:
    return await service.verify_otp(payload)


@router.post("/resend-otp", status_code=status.HTTP_200_OK)
async def resend_otp(
    payload: ResendOtpRequest,
    service: AuthService = Depends(get_auth_service),
) -> dict[str, str]:
    await service.resend_otp(payload.email)
    return {"message": "OTP sent successfully."}


@router.post("/register", response_model=AuthAccountResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: AuthRegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> AuthAccountResponse:
    return await service.register(payload)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def login(
    payload: AuthLoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await service.login(
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    payload: RefreshTokenRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await service.refresh_tokens(
        payload.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> None:
    await service.logout(payload.refresh_token)


@router.get("/me", response_model=AuthAccountResponse)
async def get_me(
    current_account: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> AuthAccountResponse:
    permissions = await service._get_account_permissions(current_account)
    data = AuthAccountResponse.model_validate(current_account)
    data.permissions = permissions
    return data


@router.patch("/me", response_model=AuthAccountResponse)
async def update_me(
    payload: AuthAccountUpdateRequest,
    current_account: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> AuthAccountResponse:
    return await service.update_account(current_account.id, payload)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChangeRequest,
    current_account: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> None:
    await service.change_password(current_account, payload)


@router.get("/me/login-history", response_model=list[LoginHistoryResponse])
async def get_my_login_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_account: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> list[LoginHistoryResponse]:
    return await service.get_login_history(current_account.id, skip=skip, limit=limit)


@router.get("/accounts", response_model=list[AuthAccountResponse])
async def list_accounts(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    _: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> list[AuthAccountResponse]:
    return await service.list_all(skip=skip, limit=limit)


@router.get("/accounts/{account_id}", response_model=AuthAccountResponse)
async def get_account(
    account_id: UUID,
    _: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> AuthAccountResponse:
    return await service.get_or_404(account_id)


@router.patch("/accounts/{account_id}", response_model=AuthAccountResponse)
async def update_account(
    account_id: UUID,
    payload: AuthAccountUpdateRequest,
    _: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> AuthAccountResponse:
    return await service.update_account(account_id, payload)


@router.get("/accounts/{account_id}/login-history", response_model=list[LoginHistoryResponse])
async def get_account_login_history(
    account_id: UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _: AuthAccount = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> list[LoginHistoryResponse]:
    return await service.get_login_history(account_id, skip=skip, limit=limit)
