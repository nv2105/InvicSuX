from __future__ import annotations

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import safe_decode_token
from app.models.auth import User
from app.models.enums import UserStatus
from app.repositories.user_repository import UserRepository
from app.services.rbac_service import RBACService

DBSession = Annotated[AsyncSession, Depends(get_db_session)]


async def get_current_user(
    db: DBSession,
    authorization: Annotated[str | None, Header(alias='Authorization')] = None,
) -> User:
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing bearer token.')

    token = authorization.removeprefix('Bearer ').strip()
    payload = safe_decode_token(token)
    if not payload or payload.get('type') != 'access':
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid access token.')

    try:
        user_id = UUID(str(payload.get('sub')))
    except (TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token subject.')

    user = await UserRepository(db).get_with_assignments(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found.')
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User account is not active.')
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def has_permission(permission_code: str) -> Callable[[User, AsyncSession], User]:
    async def dependency(current_user: CurrentUser, db: DBSession) -> User:
        permissions = await RBACService(db).get_user_permission_codes(current_user.id)
        if permission_code not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f'Missing required permission: {permission_code}',
            )
        return current_user

    return dependency
