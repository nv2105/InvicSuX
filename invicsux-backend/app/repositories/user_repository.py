from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.auth import User
from app.models.inventory import UserWarehouse
from app.models.rbac import Permission, Role, RolePermission, UserRole


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _assignment_options(self):
        return (
            selectinload(User.user_roles)
            .selectinload(UserRole.role)
            .selectinload(Role.role_permissions)
            .selectinload(RolePermission.permission),
            selectinload(User.warehouse_assignments),
        )

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_with_assignments(self, user_id: UUID) -> User | None:
        result = await self.db.execute(
            select(User)
            .options(*self._assignment_options())
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_identifier(self, identifier: str, with_assignments: bool = False) -> User | None:
        normalized = identifier.strip().lower()
        query = select(User)
        if with_assignments:
            query = query.options(*self._assignment_options())
        if '@' in normalized:
            query = query.where(func.lower(User.email) == normalized)
        else:
            query = query.where(func.lower(User.login_id) == normalized)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def login_id_exists(self, login_id: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(func.lower(User.login_id) == login_id.strip().lower())
        )
        return result.scalar_one_or_none() is not None

    async def email_exists(self, email: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(func.lower(User.email) == email.strip().lower())
        )
        return result.scalar_one_or_none() is not None

    async def phone_exists(self, phone: str) -> bool:
        result = await self.db.execute(select(User.id).where(User.phone == phone.strip()))
        return result.scalar_one_or_none() is not None

    async def add(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user
