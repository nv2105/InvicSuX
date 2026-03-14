from __future__ import annotations

from uuid import UUID

from sqlalchemy import Boolean, Enum as SQLEnum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import PermissionAction


class Module(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'modules'
    __table_args__ = (
        UniqueConstraint('module_name', name='uq_modules_module_name'),
        UniqueConstraint('route_path', name='uq_modules_route_path'),
        Index('ix_modules_display_order', 'display_order'),
    )

    module_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    icon: Mapped[str | None] = mapped_column(String(100))
    route_path: Mapped[str] = mapped_column(String(150), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    pages: Mapped[list['Page']] = relationship(back_populates='module', cascade='all, delete-orphan')
    permissions: Mapped[list['Permission']] = relationship(back_populates='module')


class Page(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'pages'
    __table_args__ = (
        UniqueConstraint('module_id', 'page_name', name='uq_pages_module_page_name'),
        UniqueConstraint('route', name='uq_pages_route'),
        Index('ix_pages_module_display_order', 'module_id', 'display_order'),
    )

    module_id: Mapped[UUID] = mapped_column(ForeignKey('modules.id', ondelete='CASCADE'), nullable=False, index=True)
    page_name: Mapped[str] = mapped_column(String(100), nullable=False)
    route: Mapped[str] = mapped_column(String(150), nullable=False)
    component_name: Mapped[str | None] = mapped_column(String(150))
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    module: Mapped[Module] = relationship(back_populates='pages')
    permissions: Mapped[list['Permission']] = relationship(back_populates='page')


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'roles'

    role_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    user_roles: Mapped[list['UserRole']] = relationship(back_populates='role', cascade='all, delete-orphan')
    role_permissions: Mapped[list['RolePermission']] = relationship(back_populates='role', cascade='all, delete-orphan')


class Permission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'permissions'
    __table_args__ = (
        UniqueConstraint('module_id', 'page_id', 'action', name='uq_permissions_module_page_action'),
        Index('ix_permissions_module_page', 'module_id', 'page_id'),
        Index('ix_permissions_action_active', 'action', 'is_active'),
    )

    permission_code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    module_id: Mapped[UUID | None] = mapped_column(ForeignKey('modules.id', ondelete='SET NULL'), index=True)
    page_id: Mapped[UUID | None] = mapped_column(ForeignKey('pages.id', ondelete='SET NULL'), index=True)
    action: Mapped[PermissionAction] = mapped_column(
        SQLEnum(PermissionAction, name='permission_action'),
        nullable=False,
        default=PermissionAction.VIEW,
        server_default=PermissionAction.VIEW.value,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    module: Mapped[Module | None] = relationship(back_populates='permissions')
    page: Mapped[Page | None] = relationship(back_populates='permissions')
    role_permissions: Mapped[list['RolePermission']] = relationship(back_populates='permission', cascade='all, delete-orphan')


class UserRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'user_roles'
    __table_args__ = (UniqueConstraint('user_id', 'role_id', name='uq_user_roles_user_role'),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    role_id: Mapped[UUID] = mapped_column(ForeignKey('roles.id', ondelete='CASCADE'), nullable=False, index=True)

    user = relationship('User', back_populates='user_roles')
    role: Mapped[Role] = relationship(back_populates='user_roles')


class RolePermission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'role_permissions'
    __table_args__ = (UniqueConstraint('role_id', 'permission_id', name='uq_role_permissions_role_permission'),)

    role_id: Mapped[UUID] = mapped_column(ForeignKey('roles.id', ondelete='CASCADE'), nullable=False, index=True)
    permission_id: Mapped[UUID] = mapped_column(ForeignKey('permissions.id', ondelete='CASCADE'), nullable=False, index=True)

    role: Mapped[Role] = relationship(back_populates='role_permissions')
    permission: Mapped[Permission] = relationship(back_populates='role_permissions')
