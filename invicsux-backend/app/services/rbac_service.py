from __future__ import annotations

from uuid import UUID

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import User
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.schemas.auth import UserContext


class RBACService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_user_role_names(self, user_id: UUID) -> list[str]:
        result = await self.db.execute(
            select(distinct(Role.role_name))
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id)
            .order_by(Role.role_name)
        )
        return list(result.scalars().all())

    async def get_user_permission_codes(self, user_id: UUID) -> list[str]:
        user = await self.db.get(User, user_id)
        role_names = await self.get_user_role_names(user_id)
        if user and (user.is_superuser or 'SUPER_ADMIN' in role_names):
            result = await self.db.execute(select(Permission.permission_code).order_by(Permission.permission_code))
            return list(result.scalars().all())

        result = await self.db.execute(
            select(distinct(Permission.permission_code))
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id)
            .order_by(Permission.permission_code)
        )
        return list(result.scalars().all())

    async def get_user_warehouse_ids(self, user_id: UUID) -> list[UUID]:
        from app.models.inventory import UserWarehouse

        result = await self.db.execute(
            select(UserWarehouse.warehouse_id)
            .where(UserWarehouse.user_id == user_id)
            .order_by(UserWarehouse.warehouse_id)
        )
        return list(result.scalars().all())

    async def build_user_context(self, user: User) -> UserContext:
        role_names = sorted({assignment.role.role_name for assignment in user.user_roles if assignment.role})
        if user.is_superuser or 'SUPER_ADMIN' in role_names:
            permission_codes = await self.get_user_permission_codes(user.id)
        else:
            permission_codes = sorted(
                {
                    mapping.permission.permission_code
                    for assignment in user.user_roles
                    if assignment.role
                    for mapping in assignment.role.role_permissions
                    if mapping.permission
                }
            )
        warehouse_ids = [assignment.warehouse_id for assignment in user.warehouse_assignments]
        return UserContext(
            id=user.id,
            login_id=user.login_id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            phone=user.phone,
            status=user.status,
            is_superuser=user.is_superuser,
            role_names=role_names,
            permission_codes=permission_codes,
            warehouse_ids=warehouse_ids,
            last_login=user.last_login,
        )
