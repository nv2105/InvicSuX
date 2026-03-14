from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import AuditLog, LoginAttempt, OtpCode, RefreshToken
from app.models.enums import OtpPurpose


class AuthRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add_refresh_token(
        self,
        *,
        user_id: UUID,
        jti: str,
        token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> RefreshToken:
        token = RefreshToken(
            user_id=user_id,
            jti=jti,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_refresh_token_by_jti(self, jti: str) -> RefreshToken | None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token: RefreshToken, revoked_at: datetime) -> None:
        token.revoked_at = revoked_at
        await self.db.flush()

    async def revoke_user_refresh_tokens(self, user_id: UUID, revoked_at: datetime) -> None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.user_id == user_id))
        for token in result.scalars().all():
            if token.revoked_at is None:
                token.revoked_at = revoked_at
        await self.db.flush()

    async def add_otp_code(
        self,
        *,
        user_id: UUID,
        purpose: OtpPurpose,
        code_hash: str,
        expires_at: datetime,
    ) -> OtpCode:
        otp = OtpCode(user_id=user_id, purpose=purpose, code_hash=code_hash, expires_at=expires_at)
        self.db.add(otp)
        await self.db.flush()
        return otp

    async def get_latest_active_otp(self, user_id: UUID, purpose: OtpPurpose, now: datetime) -> OtpCode | None:
        result = await self.db.execute(
            select(OtpCode)
            .where(
                OtpCode.user_id == user_id,
                OtpCode.purpose == purpose,
                OtpCode.consumed_at.is_(None),
                OtpCode.expires_at >= now,
            )
            .order_by(OtpCode.created_at.desc())
        )
        return result.scalars().first()

    async def consume_otp(self, otp_code: OtpCode, consumed_at: datetime) -> None:
        otp_code.consumed_at = consumed_at
        await self.db.flush()

    async def add_audit_log(
        self,
        *,
        user_id: UUID | None,
        action_type: str,
        module: str,
        description: str,
        ip_address: str | None,
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action_type=action_type,
            module=module,
            description=description,
            ip_address=ip_address,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    async def add_login_attempt(
        self,
        *,
        user_id: UUID | None,
        login_identifier: str,
        success: bool,
        ip_address: str | None,
        failure_reason: str | None,
    ) -> LoginAttempt:
        attempt = LoginAttempt(
            user_id=user_id,
            login_identifier=login_identifier,
            success=success,
            ip_address=ip_address,
            failure_reason=failure_reason,
        )
        self.db.add(attempt)
        await self.db.flush()
        return attempt
