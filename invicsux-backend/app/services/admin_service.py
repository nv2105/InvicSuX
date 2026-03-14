from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_password_hash, validate_login_id, validate_password_strength
from app.models.auth import AuditLog, User
from app.models.inventory import UserWarehouse, Warehouse
from app.models.rbac import Module, Page, Permission, Role, RolePermission, UserRole
from app.schemas.admin import (
    AdminAccessReferenceResponse,
    AdminModuleReference,
    AdminPageReference,
    AdminPermissionSummary,
    AdminPermissionUpsertRequest,
    AdminRoleSummary,
    AdminRoleUpsertRequest,
    AdminUserSummary,
    AdminUserUpsertRequest,
    AdminWarehouseReference,
    AuditLogResponse,
)
from app.services.audit_service import AuditService
from app.repositories.auth_repository import AuthRepository


class AdminConflictError(Exception):
    pass


class AdminNotFoundError(Exception):
    pass


class AdminValidationError(Exception):
    pass


class AdminService:
    def __init__(self, db: AsyncSession, current_user: User) -> None:
        self.db = db
        self.current_user = current_user
        self.audit_service = AuditService(AuthRepository(db))

    async def list_users(self, search: str | None = None) -> list[AdminUserSummary]:
        query = select(User).options(
            selectinload(User.user_roles).selectinload(UserRole.role),
            selectinload(User.warehouse_assignments),
        ).order_by(User.first_name.asc(), User.last_name.asc())
        if search:
            pattern = f"%{search.strip()}%"
            query = query.where(
                or_(
                    User.login_id.ilike(pattern),
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.email.ilike(pattern),
                )
            )
        users = list((await self.db.execute(query)).scalars().unique().all())
        return [self._serialize_user(user) for user in users]

    async def create_user(self, payload: AdminUserUpsertRequest, *, ip_address: str | None) -> AdminUserSummary:
        validate_login_id(payload.login_id)
        if not payload.password:
            raise AdminValidationError('Password is required when creating a user.')
        validate_password_strength(payload.password)
        await self._ensure_user_uniqueness(payload)
        await self._validate_role_ids(payload.role_ids)
        await self._validate_warehouse_ids(payload.warehouse_ids, payload.default_warehouse_id)

        user = User(
            login_id=payload.login_id.strip(),
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            email=payload.email.strip().lower(),
            phone=payload.phone.strip() if payload.phone else None,
            password_hash=get_password_hash(payload.password),
            status=payload.status,
            is_superuser=payload.is_superuser,
            password_last_changed=datetime.now(UTC),
        )
        self.db.add(user)
        await self.db.flush()
        await self._sync_user_roles(user, payload.role_ids)
        await self._sync_user_warehouses(user, payload.warehouse_ids, payload.default_warehouse_id)
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_USER_CREATE',
            module='ADMIN_USERS',
            description=f'Created user {user.login_id}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        hydrated = await self._get_user_or_error(user.id)
        return self._serialize_user(hydrated)

    async def update_user(self, user_id: UUID, payload: AdminUserUpsertRequest, *, ip_address: str | None) -> AdminUserSummary:
        user = await self._get_user_or_error(user_id)
        validate_login_id(payload.login_id)
        if payload.password:
            validate_password_strength(payload.password)
        await self._ensure_user_uniqueness(payload, user_id)
        await self._validate_role_ids(payload.role_ids)
        await self._validate_warehouse_ids(payload.warehouse_ids, payload.default_warehouse_id)

        user.login_id = payload.login_id.strip()
        user.first_name = payload.first_name.strip()
        user.last_name = payload.last_name.strip()
        user.email = payload.email.strip().lower()
        user.phone = payload.phone.strip() if payload.phone else None
        user.status = payload.status
        user.is_superuser = payload.is_superuser
        if payload.password:
            user.password_hash = get_password_hash(payload.password)
            user.password_last_changed = datetime.now(UTC)
        await self._sync_user_roles(user, payload.role_ids)
        await self._sync_user_warehouses(user, payload.warehouse_ids, payload.default_warehouse_id)
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_USER_UPDATE',
            module='ADMIN_USERS',
            description=f'Updated user {user.login_id}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        hydrated = await self._get_user_or_error(user_id)
        return self._serialize_user(hydrated)

    async def list_roles(self) -> list[AdminRoleSummary]:
        query = select(Role).options(selectinload(Role.role_permissions).selectinload(RolePermission.permission)).order_by(Role.role_name.asc())
        roles = list((await self.db.execute(query)).scalars().unique().all())
        return [self._serialize_role(role) for role in roles]

    async def create_role(self, payload: AdminRoleUpsertRequest, *, ip_address: str | None) -> AdminRoleSummary:
        await self._ensure_role_name_unique(payload.role_name)
        await self._validate_permission_ids(payload.permission_ids)
        role = Role(role_name=payload.role_name.strip(), description=payload.description.strip() if payload.description else None, is_active=payload.is_active)
        self.db.add(role)
        await self.db.flush()
        await self._sync_role_permissions(role, payload.permission_ids)
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_ROLE_CREATE',
            module='ADMIN_ROLES',
            description=f'Created role {role.role_name}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._serialize_role(await self._get_role_or_error(role.id))

    async def update_role(self, role_id: UUID, payload: AdminRoleUpsertRequest, *, ip_address: str | None) -> AdminRoleSummary:
        role = await self._get_role_or_error(role_id)
        await self._ensure_role_name_unique(payload.role_name, role_id)
        await self._validate_permission_ids(payload.permission_ids)
        role.role_name = payload.role_name.strip()
        role.description = payload.description.strip() if payload.description else None
        role.is_active = payload.is_active
        await self._sync_role_permissions(role, payload.permission_ids)
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_ROLE_UPDATE',
            module='ADMIN_ROLES',
            description=f'Updated role {role.role_name}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._serialize_role(await self._get_role_or_error(role_id))

    async def list_permissions(self) -> list[AdminPermissionSummary]:
        query = select(Permission).options(selectinload(Permission.module), selectinload(Permission.page)).order_by(Permission.permission_code.asc())
        permissions = list((await self.db.execute(query)).scalars().unique().all())
        return [self._serialize_permission(permission) for permission in permissions]

    async def create_permission(self, payload: AdminPermissionUpsertRequest, *, ip_address: str | None) -> AdminPermissionSummary:
        await self._ensure_permission_code_unique(payload.permission_code)
        await self._validate_module_page(payload.module_id, payload.page_id)
        permission = Permission(
            permission_code=payload.permission_code.strip().upper(),
            description=payload.description.strip() if payload.description else None,
            module_id=payload.module_id,
            page_id=payload.page_id,
            action=payload.action,
            is_active=payload.is_active,
        )
        self.db.add(permission)
        await self.db.flush()
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_PERMISSION_CREATE',
            module='ADMIN_PERMISSIONS',
            description=f'Created permission {permission.permission_code}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._serialize_permission(await self._get_permission_or_error(permission.id))

    async def update_permission(self, permission_id: UUID, payload: AdminPermissionUpsertRequest, *, ip_address: str | None) -> AdminPermissionSummary:
        permission = await self._get_permission_or_error(permission_id)
        await self._ensure_permission_code_unique(payload.permission_code, permission_id)
        await self._validate_module_page(payload.module_id, payload.page_id)
        permission.permission_code = payload.permission_code.strip().upper()
        permission.description = payload.description.strip() if payload.description else None
        permission.module_id = payload.module_id
        permission.page_id = payload.page_id
        permission.action = payload.action
        permission.is_active = payload.is_active
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type='ADMIN_PERMISSION_UPDATE',
            module='ADMIN_PERMISSIONS',
            description=f'Updated permission {permission.permission_code}.',
            ip_address=ip_address,
        )
        await self.db.commit()
        return self._serialize_permission(await self._get_permission_or_error(permission_id))

    async def get_access_reference(self) -> AdminAccessReferenceResponse:
        module_query = select(Module).options(selectinload(Module.pages)).order_by(Module.display_order.asc(), Module.module_name.asc())
        warehouse_query = select(Warehouse).order_by(Warehouse.name.asc())
        modules = list((await self.db.execute(module_query)).scalars().unique().all())
        warehouses = list((await self.db.execute(warehouse_query)).scalars().unique().all())
        return AdminAccessReferenceResponse(
            modules=[
                AdminModuleReference(
                    id=module.id,
                    module_name=module.module_name,
                    icon=module.icon,
                    route_path=module.route_path,
                    display_order=module.display_order,
                    is_active=module.is_active,
                    pages=[
                        AdminPageReference(
                            id=page.id,
                            module_id=page.module_id,
                            page_name=page.page_name,
                            route=page.route,
                            component_name=page.component_name,
                            display_order=page.display_order,
                            is_active=page.is_active,
                        )
                        for page in sorted(module.pages, key=lambda item: (item.display_order, item.page_name.lower()))
                    ],
                )
                for module in modules
            ],
            warehouses=[
                AdminWarehouseReference(id=warehouse.id, name=warehouse.name, short_code=warehouse.short_code, status=warehouse.status)
                for warehouse in warehouses
            ],
        )

    async def list_audit_logs(self, module: str | None = None, action_type: str | None = None, search: str | None = None) -> list[AuditLogResponse]:
        query = select(AuditLog).options(selectinload(AuditLog.user)).order_by(AuditLog.created_at.desc())
        if module:
            query = query.where(AuditLog.module == module)
        if action_type:
            query = query.where(AuditLog.action_type == action_type)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.where(
                or_(
                    AuditLog.description.ilike(pattern),
                    AuditLog.module.ilike(pattern),
                    AuditLog.action_type.ilike(pattern),
                )
            )
        logs = list((await self.db.execute(query)).scalars().unique().all())
        return [
            AuditLogResponse(
                id=log.id,
                user_id=log.user_id,
                user_name=f'{log.user.first_name} {log.user.last_name}'.strip() if log.user else None,
                action_type=log.action_type,
                module=log.module,
                description=log.description,
                ip_address=log.ip_address,
                created_at=log.created_at,
            )
            for log in logs
        ]

    async def _get_user_or_error(self, user_id: UUID) -> User:
        query = select(User).options(selectinload(User.user_roles).selectinload(UserRole.role), selectinload(User.warehouse_assignments)).where(User.id == user_id)
        user = (await self.db.execute(query)).scalar_one_or_none()
        if user is None:
            raise AdminNotFoundError('User not found.')
        return user

    async def _get_role_or_error(self, role_id: UUID) -> Role:
        query = select(Role).options(selectinload(Role.role_permissions).selectinload(RolePermission.permission)).where(Role.id == role_id)
        role = (await self.db.execute(query)).scalar_one_or_none()
        if role is None:
            raise AdminNotFoundError('Role not found.')
        return role

    async def _get_permission_or_error(self, permission_id: UUID) -> Permission:
        query = select(Permission).options(selectinload(Permission.module), selectinload(Permission.page)).where(Permission.id == permission_id)
        permission = (await self.db.execute(query)).scalar_one_or_none()
        if permission is None:
            raise AdminNotFoundError('Permission not found.')
        return permission

    async def _ensure_user_uniqueness(self, payload: AdminUserUpsertRequest, user_id: UUID | None = None) -> None:
        login_query = select(User.id).where(func.lower(User.login_id) == payload.login_id.strip().lower())
        email_query = select(User.id).where(func.lower(User.email) == payload.email.strip().lower())
        phone_query = select(User.id).where(User.phone == payload.phone.strip()) if payload.phone else None
        if user_id:
            login_query = login_query.where(User.id != user_id)
            email_query = email_query.where(User.id != user_id)
            if phone_query is not None:
                phone_query = phone_query.where(User.id != user_id)
        if (await self.db.execute(login_query)).scalar_one_or_none():
            raise AdminConflictError('Login ID already exists.')
        if (await self.db.execute(email_query)).scalar_one_or_none():
            raise AdminConflictError('Email already exists.')
        if phone_query is not None and (await self.db.execute(phone_query)).scalar_one_or_none():
            raise AdminConflictError('Phone number already exists.')

    async def _ensure_role_name_unique(self, role_name: str, role_id: UUID | None = None) -> None:
        query = select(Role.id).where(func.lower(Role.role_name) == role_name.strip().lower())
        if role_id:
            query = query.where(Role.id != role_id)
        if (await self.db.execute(query)).scalar_one_or_none():
            raise AdminConflictError('Role name already exists.')

    async def _ensure_permission_code_unique(self, permission_code: str, permission_id: UUID | None = None) -> None:
        query = select(Permission.id).where(func.upper(Permission.permission_code) == permission_code.strip().upper())
        if permission_id:
            query = query.where(Permission.id != permission_id)
        if (await self.db.execute(query)).scalar_one_or_none():
            raise AdminConflictError('Permission code already exists.')

    async def _validate_role_ids(self, role_ids: list[UUID]) -> None:
        if not role_ids:
            return
        result = await self.db.execute(select(Role.id).where(Role.id.in_(role_ids)))
        found_ids = set(result.scalars().all())
        missing = set(role_ids) - found_ids
        if missing:
            raise AdminValidationError('One or more selected roles do not exist.')

    async def _validate_permission_ids(self, permission_ids: list[UUID]) -> None:
        if not permission_ids:
            return
        result = await self.db.execute(select(Permission.id).where(Permission.id.in_(permission_ids)))
        found_ids = set(result.scalars().all())
        if set(permission_ids) - found_ids:
            raise AdminValidationError('One or more selected permissions do not exist.')

    async def _validate_warehouse_ids(self, warehouse_ids: list[UUID], default_warehouse_id: UUID | None) -> None:
        if not warehouse_ids and default_warehouse_id:
            raise AdminValidationError('Default warehouse must be part of assigned warehouses.')
        if warehouse_ids:
            result = await self.db.execute(select(Warehouse.id).where(Warehouse.id.in_(warehouse_ids)))
            found_ids = set(result.scalars().all())
            if set(warehouse_ids) - found_ids:
                raise AdminValidationError('One or more selected warehouses do not exist.')
        if default_warehouse_id and default_warehouse_id not in set(warehouse_ids):
            raise AdminValidationError('Default warehouse must be part of assigned warehouses.')

    async def _validate_module_page(self, module_id: UUID | None, page_id: UUID | None) -> None:
        module = await self.db.get(Module, module_id) if module_id else None
        page = await self.db.get(Page, page_id) if page_id else None
        if module_id and module is None:
            raise AdminValidationError('Selected module does not exist.')
        if page_id and page is None:
            raise AdminValidationError('Selected page does not exist.')
        if module and page and page.module_id != module.id:
            raise AdminValidationError('Selected page does not belong to the selected module.')
        if page and module is None:
            raise AdminValidationError('Module is required when page is selected.')

    async def _sync_user_roles(self, user: User, role_ids: list[UUID]) -> None:
        current = {assignment.role_id: assignment for assignment in user.user_roles}
        desired = set(role_ids)
        for role_id, assignment in list(current.items()):
            if role_id not in desired:
                await self.db.delete(assignment)
        for role_id in desired - set(current):
            self.db.add(UserRole(user_id=user.id, role_id=role_id))
        await self.db.flush()

    async def _sync_user_warehouses(self, user: User, warehouse_ids: list[UUID], default_warehouse_id: UUID | None) -> None:
        current = {assignment.warehouse_id: assignment for assignment in user.warehouse_assignments}
        desired = set(warehouse_ids)
        for warehouse_id, assignment in list(current.items()):
            if warehouse_id not in desired:
                await self.db.delete(assignment)
        for warehouse_id in desired:
            assignment = current.get(warehouse_id)
            if assignment is None:
                assignment = UserWarehouse(user_id=user.id, warehouse_id=warehouse_id)
                self.db.add(assignment)
            assignment.is_default = warehouse_id == default_warehouse_id
        await self.db.flush()

    async def _sync_role_permissions(self, role: Role, permission_ids: list[UUID]) -> None:
        current = {mapping.permission_id: mapping for mapping in role.role_permissions}
        desired = set(permission_ids)
        for permission_id, mapping in list(current.items()):
            if permission_id not in desired:
                await self.db.delete(mapping)
        for permission_id in desired - set(current):
            self.db.add(RolePermission(role_id=role.id, permission_id=permission_id))
        await self.db.flush()

    def _serialize_user(self, user: User) -> AdminUserSummary:
        role_ids = [assignment.role_id for assignment in user.user_roles]
        role_names = sorted([assignment.role.role_name for assignment in user.user_roles if assignment.role])
        warehouse_ids = [assignment.warehouse_id for assignment in user.warehouse_assignments]
        default_warehouse = next((assignment.warehouse_id for assignment in user.warehouse_assignments if assignment.is_default), None)
        return AdminUserSummary(
            id=user.id,
            login_id=user.login_id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            phone=user.phone,
            status=user.status,
            is_superuser=user.is_superuser,
            last_login=user.last_login,
            login_attempts=user.login_attempts,
            account_locked_until=user.account_locked_until,
            role_ids=role_ids,
            role_names=role_names,
            warehouse_ids=warehouse_ids,
            default_warehouse_id=default_warehouse,
        )

    def _serialize_role(self, role: Role) -> AdminRoleSummary:
        permission_ids = [mapping.permission_id for mapping in role.role_permissions]
        permission_codes = sorted([mapping.permission.permission_code for mapping in role.role_permissions if mapping.permission])
        return AdminRoleSummary(
            id=role.id,
            role_name=role.role_name,
            description=role.description,
            is_active=role.is_active,
            permission_ids=permission_ids,
            permission_codes=permission_codes,
        )

    def _serialize_permission(self, permission: Permission) -> AdminPermissionSummary:
        return AdminPermissionSummary(
            id=permission.id,
            permission_code=permission.permission_code,
            description=permission.description,
            module_id=permission.module_id,
            module_name=permission.module.module_name if permission.module else None,
            page_id=permission.page_id,
            page_name=permission.page.page_name if permission.page else None,
            action=permission.action,
            is_active=permission.is_active,
        )
