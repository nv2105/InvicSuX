from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_login_id, validate_password_strength
from app.models.enums import UserStatus


class SignupRequest(BaseModel):
    login_id: str = Field(min_length=6, max_length=12)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=25)
    password: str

    @field_validator('login_id')
    @classmethod
    def validate_login_id_field(cls, value: str) -> str:
        validate_login_id(value)
        return value.strip()

    @field_validator('password')
    @classmethod
    def validate_password_field(cls, value: str) -> str:
        validate_password_strength(value)
        return value


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class PasswordResetRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)


class PasswordResetConfirmRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    otp_code: str = Field(min_length=6, max_length=6)
    new_password: str

    @field_validator('new_password')
    @classmethod
    def validate_password_field(cls, value: str) -> str:
        validate_password_strength(value)
        return value


class UserContext(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    login_id: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    status: UserStatus
    is_superuser: bool
    role_names: list[str] = []
    permission_codes: list[str] = []
    warehouse_ids: list[UUID] = []
    last_login: datetime | None = None


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime
    user: UserContext


class PasswordResetOtpResponse(BaseModel):
    message: str
    expires_in_minutes: int
    otp_code: str | None = None
