from __future__ import annotations

from typing import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.auth import User
from app.schemas.admin import (
    AdminAccessReferenceResponse,
    AdminPermissionSummary,
    AdminPermissionUpsertRequest,
    AdminRoleSummary,
    AdminRoleUpsertRequest,
    AdminUserSummary,
    AdminUserUpsertRequest,
    AuditLogResponse,
)
from app.services.admin_service import AdminConflictError, AdminNotFoundError, AdminService, AdminValidationError
from app.services.rbac_service import RBACService

router = APIRouter()


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get('x-forwarded-for')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.client.host if request.client else None


async def require_admin_access(current_user: CurrentUser, db=Depends(get_db_session)) -> User:
    if current_user.is_superuser:
        return current_user
    permissions = await RBACService(db).get_user_permission_codes(current_user.id)
    admin_permissions = {
        'VIEW_USERS',
        'MANAGE_USERS',
        'VIEW_ROLES',
        'MANAGE_ROLES',
        'VIEW_PERMISSIONS',
        'MANAGE_PERMISSIONS',
        'VIEW_AUDIT_LOGS',
        'MANAGE_ADMIN',
    }
    if not admin_permissions.intersection(permissions):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Admin access required.')
    return current_user


def get_service(current_user: User = Depends(require_admin_access), db=Depends(get_db_session)) -> AdminService:
    return AdminService(db, current_user)


@router.get('/users', response_model=list[AdminUserSummary])
async def list_users(search: str | None = None, service: AdminService = Depends(get_service)):
    return await service.list_users(search)


@router.post('/users', response_model=AdminUserSummary, status_code=status.HTTP_201_CREATED)
async def create_user(payload: AdminUserUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.create_user(payload, ip_address=_client_ip(request))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.put('/users/{user_id}', response_model=AdminUserSummary)
async def update_user(user_id: str, payload: AdminUserUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.update_user(UUID(user_id), payload, ip_address=_client_ip(request))
    except AdminNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get('/roles', response_model=list[AdminRoleSummary])
async def list_roles(service: AdminService = Depends(get_service)):
    return await service.list_roles()


@router.post('/roles', response_model=AdminRoleSummary, status_code=status.HTTP_201_CREATED)
async def create_role(payload: AdminRoleUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.create_role(payload, ip_address=_client_ip(request))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.put('/roles/{role_id}', response_model=AdminRoleSummary)
async def update_role(role_id: str, payload: AdminRoleUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.update_role(UUID(role_id), payload, ip_address=_client_ip(request))
    except AdminNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get('/permissions', response_model=list[AdminPermissionSummary])
async def list_permissions(service: AdminService = Depends(get_service)):
    return await service.list_permissions()


@router.post('/permissions', response_model=AdminPermissionSummary, status_code=status.HTTP_201_CREATED)
async def create_permission(payload: AdminPermissionUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.create_permission(payload, ip_address=_client_ip(request))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.put('/permissions/{permission_id}', response_model=AdminPermissionSummary)
async def update_permission(permission_id: str, payload: AdminPermissionUpsertRequest, request: Request, service: AdminService = Depends(get_service)):
    try:
        return await service.update_permission(UUID(permission_id), payload, ip_address=_client_ip(request))
    except AdminNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except AdminConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AdminValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get('/access-reference', response_model=AdminAccessReferenceResponse)
async def get_access_reference(service: AdminService = Depends(get_service)):
    return await service.get_access_reference()


@router.get('/audit-logs', response_model=list[AuditLogResponse])
async def list_audit_logs(module: str | None = None, action_type: str | None = None, search: str | None = None, service: AdminService = Depends(get_service)):
    return await service.list_audit_logs(module=module, action_type=action_type, search=search)
