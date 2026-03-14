from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import User
from app.models.inventory import Contact, Location, Product, Warehouse
from app.repositories.auth_repository import AuthRepository
from app.services.audit_service import AuditService


class InventoryError(Exception):
    pass


class InventoryNotFoundError(InventoryError):
    pass


class InventoryConflictError(InventoryError):
    pass


class InventoryAccessError(InventoryError):
    pass


@dataclass
class StockAvailabilityResult:
    is_available: bool
    shortages: list[dict[str, Any]]


class InventoryBaseService:
    def __init__(self, db: AsyncSession, current_user: User) -> None:
        self.db = db
        self.current_user = current_user
        self.audit_service = AuditService(AuthRepository(db))

    @property
    def allowed_warehouse_ids(self) -> set[UUID]:
        if self.current_user.is_superuser:
            return set()
        return {assignment.warehouse_id for assignment in self.current_user.warehouse_assignments}

    def is_unrestricted(self) -> bool:
        return self.current_user.is_superuser or not self.allowed_warehouse_ids

    def assert_warehouse_access(self, *warehouse_ids: UUID | None) -> None:
        if self.is_unrestricted():
            return
        blocked = [warehouse_id for warehouse_id in warehouse_ids if warehouse_id and warehouse_id not in self.allowed_warehouse_ids]
        if blocked:
            raise InventoryAccessError('User does not have access to one or more selected warehouses.')

    async def get_warehouse(self, warehouse_id: UUID) -> Warehouse:
        warehouse = await self.db.get(Warehouse, warehouse_id)
        if warehouse is None:
            raise InventoryNotFoundError('Warehouse not found.')
        return warehouse

    async def get_location(self, location_id: UUID | None) -> Location | None:
        if location_id is None:
            return None
        location = await self.db.get(Location, location_id)
        if location is None:
            raise InventoryNotFoundError('Location not found.')
        return location

    async def get_contact(self, contact_id: UUID | None) -> Contact | None:
        if contact_id is None:
            return None
        contact = await self.db.get(Contact, contact_id)
        if contact is None:
            raise InventoryNotFoundError('Contact not found.')
        return contact

    async def get_product_map(self, product_ids: Iterable[UUID]) -> dict[UUID, Product]:
        unique_ids = list(dict.fromkeys(product_ids))
        if not unique_ids:
            return {}
        result = await self.db.execute(select(Product).where(Product.id.in_(unique_ids)))
        products = {product.id: product for product in result.scalars().all()}
        if len(products) != len(unique_ids):
            raise InventoryNotFoundError('One or more products were not found.')
        return products

    async def ensure_location_belongs_to_warehouse(self, location_id: UUID | None, warehouse_id: UUID | None) -> None:
        if location_id is None or warehouse_id is None:
            return
        location = await self.get_location(location_id)
        if location and location.warehouse_id != warehouse_id:
            raise InventoryConflictError('Selected location does not belong to the selected warehouse.')

    def ensure_unique_products(self, product_ids: Iterable[UUID]) -> None:
        items = list(product_ids)
        if len(items) != len(set(items)):
            raise InventoryConflictError('Duplicate products are not allowed in a single document.')

    async def generate_reference(self, model: type, warehouse_id: UUID, operation_code: str) -> str:
        warehouse = await self.get_warehouse(warehouse_id)
        prefix = f'{warehouse.short_code}/{operation_code}/'
        result = await self.db.execute(select(func.count(model.id)).where(model.reference.like(f'{prefix}%')))
        next_number = (result.scalar_one() or 0) + 1
        return f'{prefix}{next_number:04d}'

    async def log_event(self, action_type: str, module: str, description: str) -> None:
        await self.audit_service.log_event(
            user_id=self.current_user.id,
            action_type=action_type,
            module=module,
            description=description,
            ip_address=None,
        )

    async def lookup_names(
        self,
        warehouse_ids: Iterable[UUID],
        location_ids: Iterable[UUID],
        contact_ids: Iterable[UUID],
        product_ids: Iterable[UUID],
    ) -> tuple[dict[UUID, Warehouse], dict[UUID, Location], dict[UUID, Contact], dict[UUID, Product]]:
        warehouse_ids = list({value for value in warehouse_ids if value})
        location_ids = list({value for value in location_ids if value})
        contact_ids = list({value for value in contact_ids if value})
        product_ids = list({value for value in product_ids if value})

        warehouse_map: dict[UUID, Warehouse] = {}
        location_map: dict[UUID, Location] = {}
        contact_map: dict[UUID, Contact] = {}
        product_map: dict[UUID, Product] = {}

        if warehouse_ids:
            result = await self.db.execute(select(Warehouse).where(Warehouse.id.in_(warehouse_ids)))
            warehouse_map = {item.id: item for item in result.scalars().all()}
        if location_ids:
            result = await self.db.execute(select(Location).where(Location.id.in_(location_ids)))
            location_map = {item.id: item for item in result.scalars().all()}
        if contact_ids:
            result = await self.db.execute(select(Contact).where(Contact.id.in_(contact_ids)))
            contact_map = {item.id: item for item in result.scalars().all()}
        if product_ids:
            result = await self.db.execute(select(Product).where(Product.id.in_(product_ids)))
            product_map = {item.id: item for item in result.scalars().all()}
        return warehouse_map, location_map, contact_map, product_map
