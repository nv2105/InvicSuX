from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import OtpPurpose, UserStatus


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'users'
    __table_args__ = (
        Index('ix_users_status_login_id', 'status', 'login_id'),
        Index('ix_users_status_email', 'status', 'email'),
    )

    login_id: Mapped[str] = mapped_column(String(12), nullable=False, unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(25), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[UserStatus] = mapped_column(
        SQLEnum(UserStatus, name='user_status'),
        nullable=False,
        default=UserStatus.ACTIVE,
        server_default=UserStatus.ACTIVE.value,
        index=True,
    )
    profile_image: Mapped[str | None] = mapped_column(String(500))
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    login_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    account_locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_last_changed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_superuser: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default='false')

    user_roles = relationship('UserRole', back_populates='user', cascade='all, delete-orphan')
    warehouse_assignments = relationship('UserWarehouse', back_populates='user', cascade='all, delete-orphan')
    refresh_tokens = relationship('RefreshToken', back_populates='user', cascade='all, delete-orphan')
    otp_codes = relationship('OtpCode', back_populates='user', cascade='all, delete-orphan')
    audit_logs = relationship('AuditLog', back_populates='user')
    login_attempt_logs = relationship('LoginAttempt', back_populates='user')


class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'refresh_tokens'
    __table_args__ = (
        Index('ix_refresh_tokens_user_expires', 'user_id', 'expires_at'),
        Index('ix_refresh_tokens_jti_hash', 'jti', 'token_hash'),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    jti: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    ip_address: Mapped[str | None] = mapped_column(String(64))

    user: Mapped[User] = relationship(back_populates='refresh_tokens')


class OtpCode(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'otp_codes'
    __table_args__ = (Index('ix_otp_codes_user_purpose_expires', 'user_id', 'purpose', 'expires_at'),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    purpose: Mapped[OtpPurpose] = mapped_column(SQLEnum(OtpPurpose, name='otp_purpose'), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')

    user: Mapped[User] = relationship(back_populates='otp_codes')


class AuditLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = 'audit_logs'
    __table_args__ = (
        Index('ix_audit_logs_module_created', 'module', 'created_at'),
        Index('ix_audit_logs_user_created', 'user_id', 'created_at'),
    )

    user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'), index=True)
    action_type: Mapped[str] = mapped_column(String(100), nullable=False)
    module: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    user: Mapped[User | None] = relationship(back_populates='audit_logs')


class LoginAttempt(UUIDPrimaryKeyMixin, Base):
    __tablename__ = 'login_attempts'
    __table_args__ = (
        Index('ix_login_attempts_identifier_attempted', 'login_identifier', 'attempted_at'),
        Index('ix_login_attempts_user_attempted', 'user_id', 'attempted_at'),
    )

    user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'), index=True)
    login_identifier: Mapped[str] = mapped_column(String(255), nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default='false')
    ip_address: Mapped[str | None] = mapped_column(String(64))
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    failure_reason: Mapped[str | None] = mapped_column(String(255))

    user: Mapped[User | None] = relationship(back_populates='login_attempt_logs')
