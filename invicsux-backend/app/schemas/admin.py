from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import PermissionAction, UserStatus, WarehouseStatus


class AdminUserSummary(BaseModel):
    id: UUID
    login_id: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    status: UserStatus
    is_superuser: bool
    last_login: datetime | None = None
    login_attempts: int
    account_locked_until: datetime | None = None
    role_ids: list[UUID]
    role_names: list[str]
    warehouse_ids: list[UUID]
    default_warehouse_id: UUID | None = None


class AdminUserUpsertRequest(BaseModel):
    login_id: str = Field(min_length=6, max_length=12)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=25)
    password: str | None = None
    status: UserStatus = UserStatus.ACTIVE
    is_superuser: bool = False
    role_ids: list[UUID] = []
    warehouse_ids: list[UUID] = []
    default_warehouse_id: UUID | None = None


class AdminRoleSummary(BaseModel):
    id: UUID
    role_name: str
    description: str | None = None
    is_active: bool
    permission_ids: list[UUID]
    permission_codes: list[str]


class AdminRoleUpsertRequest(BaseModel):
    role_name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True
    permission_ids: list[UUID] = []


class AdminPermissionSummary(BaseModel):
    id: UUID
    permission_code: str
    description: str | None = None
    module_id: UUID | None = None
    module_name: str | None = None
    page_id: UUID | None = None
    page_name: str | None = None
    action: PermissionAction
    is_active: bool


class AdminPermissionUpsertRequest(BaseModel):
    permission_code: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    module_id: UUID | None = None
    page_id: UUID | None = None
    action: PermissionAction
    is_active: bool = True


class AdminWarehouseReference(BaseModel):
    id: UUID
    name: str
    short_code: str
    status: WarehouseStatus


class AdminPageReference(BaseModel):
    id: UUID
    module_id: UUID
    page_name: str
    route: str
    component_name: str | None = None
    display_order: int
    is_active: bool


class AdminModuleReference(BaseModel):
    id: UUID
    module_name: str
    icon: str | None = None
    route_path: str
    display_order: int
    is_active: bool
    pages: list[AdminPageReference]


class AdminAccessReferenceResponse(BaseModel):
    modules: list[AdminModuleReference]
    warehouses: list[AdminWarehouseReference]


class AuditLogResponse(BaseModel):
    id: UUID
    user_id: UUID | None = None
    user_name: str | None = None
    action_type: str
    module: str
    description: str
    ip_address: str | None = None
    created_at: datetime
