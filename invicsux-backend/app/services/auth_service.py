from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_otp,
    get_password_hash,
    hash_otp,
    hash_token,
    verify_password,
)
from app.models.auth import User
from app.models.enums import OtpPurpose, UserStatus
from app.repositories.auth_repository import AuthRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetOtpResponse,
    SignupRequest,
    UserContext,
)
from app.services.audit_service import AuditService
from app.services.rbac_service import RBACService


class AuthError(Exception):
    pass


class ConflictError(AuthError):
    pass


class AuthenticationError(AuthError):
    pass


class AccountLockedError(AuthError):
    pass


class InactiveAccountError(AuthError):
    pass


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repository = UserRepository(db)
        self.auth_repository = AuthRepository(db)
        self.audit_service = AuditService(self.auth_repository)
        self.rbac_service = RBACService(db)

    async def signup(self, payload: SignupRequest, *, ip_address: str | None) -> UserContext:
        if await self.user_repository.login_id_exists(payload.login_id):
            raise ConflictError('Login ID already exists.')
        if await self.user_repository.email_exists(payload.email):
            raise ConflictError('Email already exists.')
        if payload.phone and await self.user_repository.phone_exists(payload.phone):
            raise ConflictError('Phone number already exists.')

        now = datetime.now(UTC)
        user = User(
            login_id=payload.login_id.strip(),
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            email=payload.email.strip().lower(),
            phone=payload.phone.strip() if payload.phone else None,
            password_hash=get_password_hash(payload.password),
            password_last_changed=now,
            status=UserStatus.ACTIVE,
        )
        await self.user_repository.add(user)
        await self.audit_service.log_event(
            user_id=user.id,
            action_type='SIGNUP',
            module='AUTH',
            description=f'User {user.login_id} registered.',
            ip_address=ip_address,
        )
        await self.db.commit()
        hydrated_user = await self.user_repository.get_with_assignments(user.id)
        return await self.rbac_service.build_user_context(hydrated_user or user)

    async def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str | None,
        user_agent: str | None,
    ) -> AuthResponse:
        now = datetime.now(UTC)
        user = await self.user_repository.get_by_identifier(payload.identifier, with_assignments=True)
        if user is None:
            await self.auth_repository.add_login_attempt(
                user_id=None,
                login_identifier=payload.identifier,
                success=False,
                ip_address=ip_address,
                failure_reason='invalid_credentials',
            )
            await self.audit_service.log_event(
                user_id=None,
                action_type='LOGIN_FAILED',
                module='AUTH',
                description=f'Failed login for identifier {payload.identifier}.',
                ip_address=ip_address,
            )
            await self.db.commit()
            raise AuthenticationError('Invalid login credentials.')

        if user.status == UserStatus.INACTIVE:
            await self._record_login_failure(user, payload.identifier, ip_address, 'inactive_account')
            raise InactiveAccountError('Account is inactive.')

        if user.status == UserStatus.LOCKED:
            if user.account_locked_until and user.account_locked_until <= now:
                user.status = UserStatus.ACTIVE
                user.account_locked_until = None
                user.login_attempts = 0
            else:
                await self._record_login_failure(user, payload.identifier, ip_address, 'account_locked')
                raise AccountLockedError('Account is locked. Please try again later or contact an administrator.')

        if user.account_locked_until and user.account_locked_until > now:
            user.status = UserStatus.LOCKED
            await self._record_login_failure(user, payload.identifier, ip_address, 'account_locked')
            raise AccountLockedError('Account is locked. Please try again later or contact an administrator.')

        if not verify_password(payload.password, user.password_hash):
            user.login_attempts += 1
            reason = 'invalid_credentials'
            if user.login_attempts >= settings.max_login_attempts:
                user.status = UserStatus.LOCKED
                user.account_locked_until = now + timedelta(minutes=settings.account_lock_minutes)
                reason = 'max_attempts_exceeded'
            await self._record_login_failure(user, payload.identifier, ip_address, reason)
            raise AuthenticationError('Invalid login credentials.')

        user.login_attempts = 0
        user.account_locked_until = None
        user.status = UserStatus.ACTIVE
        user.last_login = now

        access_token, access_expires_at = create_access_token(str(user.id), {'login_id': user.login_id})
        refresh_jti = uuid4().hex
        refresh_token, refresh_expires_at = create_refresh_token(str(user.id), refresh_jti)
        await self.auth_repository.add_refresh_token(
            user_id=user.id,
            jti=refresh_jti,
            token_hash=hash_token(refresh_token),
            expires_at=refresh_expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        await self.auth_repository.add_login_attempt(
            user_id=user.id,
            login_identifier=payload.identifier,
            success=True,
            ip_address=ip_address,
            failure_reason=None,
        )
        await self.audit_service.log_event(
            user_id=user.id,
            action_type='LOGIN_SUCCESS',
            module='AUTH',
            description=f'User {user.login_id} logged in.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return await self._build_auth_response(user, access_token, refresh_token, access_expires_at, refresh_expires_at)

    async def refresh_session(
        self,
        refresh_token: str,
        *,
        ip_address: str | None,
        user_agent: str | None,
    ) -> AuthResponse:
        from app.core.security import safe_decode_token

        payload = safe_decode_token(refresh_token)
        if not payload or payload.get('type') != 'refresh':
            raise AuthenticationError('Invalid refresh token.')

        try:
            user_id = UUID(str(payload.get('sub')))
        except (TypeError, ValueError):
            raise AuthenticationError('Invalid refresh token subject.')

        jti = payload.get('jti')
        if not isinstance(jti, str) or not jti:
            raise AuthenticationError('Invalid refresh token identifier.')

        token_record = await self.auth_repository.get_refresh_token_by_jti(jti)
        now = datetime.now(UTC)
        if token_record is None:
            raise AuthenticationError('Refresh token was not found.')
        if token_record.token_hash != hash_token(refresh_token):
            raise AuthenticationError('Refresh token mismatch.')
        if token_record.revoked_at is not None or token_record.expires_at <= now:
            raise AuthenticationError('Refresh token is expired or revoked.')

        user = await self.user_repository.get_with_assignments(user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            raise AuthenticationError('User is not eligible for refresh.')

        await self.auth_repository.revoke_refresh_token(token_record, now)
        new_jti = uuid4().hex
        new_access_token, access_expires_at = create_access_token(str(user.id), {'login_id': user.login_id})
        new_refresh_token, refresh_expires_at = create_refresh_token(str(user.id), new_jti)
        await self.auth_repository.add_refresh_token(
            user_id=user.id,
            jti=new_jti,
            token_hash=hash_token(new_refresh_token),
            expires_at=refresh_expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        await self.audit_service.log_event(
            user_id=user.id,
            action_type='TOKEN_REFRESH',
            module='AUTH',
            description=f'User {user.login_id} refreshed the session.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return await self._build_auth_response(
            user,
            new_access_token,
            new_refresh_token,
            access_expires_at,
            refresh_expires_at,
        )

    async def logout(self, refresh_token: str, *, ip_address: str | None) -> None:
        from app.core.security import safe_decode_token

        payload = safe_decode_token(refresh_token)
        now = datetime.now(UTC)
        if payload and payload.get('type') == 'refresh' and payload.get('jti'):
            token_record = await self.auth_repository.get_refresh_token_by_jti(str(payload['jti']))
            if token_record and token_record.revoked_at is None:
                await self.auth_repository.revoke_refresh_token(token_record, now)
                user = await self.user_repository.get_by_id(token_record.user_id)
                await self.audit_service.log_event(
                    user_id=token_record.user_id,
                    action_type='LOGOUT',
                    module='AUTH',
                    description=f'User {user.login_id if user else token_record.user_id} logged out.',
                    ip_address=ip_address,
                )
                await self.db.commit()
                return
        await self.db.commit()

    async def request_password_reset_otp(
        self,
        identifier: str,
        *,
        ip_address: str | None,
    ) -> PasswordResetOtpResponse:
        user = await self.user_repository.get_by_identifier(identifier)
        otp_value: str | None = None
        if user is not None:
            now = datetime.now(UTC)
            otp_value = generate_otp()
            expires_at = now + timedelta(minutes=settings.otp_expire_minutes)
            await self.auth_repository.add_otp_code(
                user_id=user.id,
                purpose=OtpPurpose.PASSWORD_RESET,
                code_hash=hash_otp(otp_value),
                expires_at=expires_at,
            )
            await self.audit_service.log_event(
                user_id=user.id,
                action_type='PASSWORD_RESET_OTP_REQUESTED',
                module='AUTH',
                description=f'Password reset OTP requested for user {user.login_id}.',
                ip_address=ip_address,
            )
            await self.db.commit()

        return PasswordResetOtpResponse(
            message='If the account exists, an OTP has been generated.',
            expires_in_minutes=settings.otp_expire_minutes,
            otp_code=otp_value if settings.otp_debug_mode else None,
        )

    async def reset_password(
        self,
        payload: PasswordResetConfirmRequest,
        *,
        ip_address: str | None,
    ) -> None:
        user = await self.user_repository.get_by_identifier(payload.identifier)
        if user is None:
            raise AuthenticationError('Invalid identifier or OTP code.')

        now = datetime.now(UTC)
        otp_record = await self.auth_repository.get_latest_active_otp(user.id, OtpPurpose.PASSWORD_RESET, now)
        if otp_record is None or otp_record.code_hash != hash_otp(payload.otp_code):
            if otp_record is not None:
                otp_record.attempts += 1
                await self.db.flush()
            raise AuthenticationError('Invalid identifier or OTP code.')

        await self.auth_repository.consume_otp(otp_record, now)
        user.password_hash = get_password_hash(payload.new_password)
        user.password_last_changed = now
        user.login_attempts = 0
        user.account_locked_until = None
        user.status = UserStatus.ACTIVE
        await self.auth_repository.revoke_user_refresh_tokens(user.id, now)
        await self.audit_service.log_event(
            user_id=user.id,
            action_type='PASSWORD_RESET_COMPLETED',
            module='AUTH',
            description=f'Password reset completed for user {user.login_id}.',
            ip_address=ip_address,
        )
        await self.db.commit()

    async def get_current_user_context(self, user_id: UUID) -> UserContext:
        user = await self.user_repository.get_with_assignments(user_id)
        if user is None:
            raise AuthenticationError('User not found.')
        return await self.rbac_service.build_user_context(user)

    async def _record_login_failure(
        self,
        user: User,
        identifier: str,
        ip_address: str | None,
        failure_reason: str,
    ) -> None:
        await self.auth_repository.add_login_attempt(
            user_id=user.id,
            login_identifier=identifier,
            success=False,
            ip_address=ip_address,
            failure_reason=failure_reason,
        )
        await self.audit_service.log_event(
            user_id=user.id,
            action_type='LOGIN_FAILED',
            module='AUTH',
            description=f'Failed login for user {user.login_id}.',
            ip_address=ip_address,
        )
        await self.db.commit()

    async def _build_auth_response(
        self,
        user: User,
        access_token: str,
        refresh_token: str,
        access_expires_at: datetime,
        refresh_expires_at: datetime,
    ) -> AuthResponse:
        context = await self.rbac_service.build_user_context(user)
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            access_token_expires_at=access_expires_at,
            refresh_token_expires_at=refresh_expires_at,
            user=context,
        )
