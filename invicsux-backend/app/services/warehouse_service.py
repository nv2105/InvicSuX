from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.auth import User
from app.models.inventory import Warehouse
from app.schemas.warehouses import LocationOptionResponse, WarehouseOptionResponse


class WarehouseService:
    def __init__(self, db: AsyncSession, current_user: User) -> None:
        self.db = db
        self.current_user = current_user

    async def list_warehouses(self) -> list[WarehouseOptionResponse]:
        query = select(Warehouse).options(joinedload(Warehouse.locations)).order_by(Warehouse.name.asc())
        warehouses = list((await self.db.execute(query)).scalars().unique().all())
        scoped_ids = set() if self.current_user.is_superuser else {item.warehouse_id for item in self.current_user.warehouse_assignments}

        result: list[WarehouseOptionResponse] = []
        for warehouse in warehouses:
            if scoped_ids and warehouse.id not in scoped_ids:
                continue
            result.append(
                WarehouseOptionResponse(
                    id=warehouse.id,
                    name=warehouse.name,
                    short_code=warehouse.short_code,
                    description=warehouse.description,
                    address=warehouse.address,
                    status=warehouse.status,
                    locations=[
                        LocationOptionResponse(
                            id=location.id,
                            warehouse_id=location.warehouse_id,
                            name=location.name,
                            short_code=location.short_code,
                            location_type=location.location_type,
                            description=location.description,
                            is_active=location.is_active,
                        )
                        for location in sorted(warehouse.locations, key=lambda item: item.name.lower())
                    ],
                )
            )
        return result
