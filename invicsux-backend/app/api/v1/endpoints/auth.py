from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.auth import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirmRequest,
    PasswordResetOtpResponse,
    PasswordResetRequest,
    RefreshRequest,
    SignupRequest,
    UserContext,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    AccountLockedError,
    AuthenticationError,
    AuthService,
    ConflictError,
    InactiveAccountError,
)

router = APIRouter()


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get('x-forwarded-for')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.client.host if request.client else None


@router.post('/signup', response_model=UserContext, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, request: Request, db=Depends(get_db_session)) -> UserContext:
    service = AuthService(db)
    try:
        return await service.signup(payload, ip_address=_client_ip(request))
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post('/login', response_model=AuthResponse)
async def login(payload: LoginRequest, request: Request, db=Depends(get_db_session)) -> AuthResponse:
    service = AuthService(db)
    try:
        return await service.login(
            payload,
            ip_address=_client_ip(request),
            user_agent=request.headers.get('user-agent'),
        )
    except AccountLockedError as exc:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail=str(exc))
    except InactiveAccountError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.post('/refresh', response_model=AuthResponse)
async def refresh_tokens(payload: RefreshRequest, request: Request, db=Depends(get_db_session)) -> AuthResponse:
    service = AuthService(db)
    try:
        return await service.refresh_session(
            payload.refresh_token,
            ip_address=_client_ip(request),
            user_agent=request.headers.get('user-agent'),
        )
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.post('/logout', response_model=MessageResponse)
async def logout(payload: LogoutRequest, request: Request, db=Depends(get_db_session)) -> MessageResponse:
    await AuthService(db).logout(payload.refresh_token, ip_address=_client_ip(request))
    return MessageResponse(message='Logout completed successfully.')


@router.post('/forgot-password/request-otp', response_model=PasswordResetOtpResponse)
async def request_password_reset_otp(
    payload: PasswordResetRequest,
    request: Request,
    db=Depends(get_db_session),
) -> PasswordResetOtpResponse:
    return await AuthService(db).request_password_reset_otp(payload.identifier, ip_address=_client_ip(request))


@router.post('/forgot-password/reset', response_model=MessageResponse)
async def reset_password(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db=Depends(get_db_session),
) -> MessageResponse:
    try:
        await AuthService(db).reset_password(payload, ip_address=_client_ip(request))
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return MessageResponse(message='Password has been reset successfully.')


@router.get('/me', response_model=UserContext)
async def me(current_user: CurrentUser, db=Depends(get_db_session)) -> UserContext:
    return await AuthService(db).get_current_user_context(current_user.id)
