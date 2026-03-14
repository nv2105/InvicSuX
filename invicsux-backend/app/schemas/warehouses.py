from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from app.models.enums import LocationType, WarehouseStatus


class LocationOptionResponse(BaseModel):
    id: UUID
    warehouse_id: UUID
    name: str
    short_code: str
    location_type: LocationType
    description: str | None = None
    is_active: bool


class WarehouseOptionResponse(BaseModel):
    id: UUID
    name: str
    short_code: str
    description: str | None = None
    address: str | None = None
    status: WarehouseStatus
    locations: list[LocationOptionResponse]
