from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductStockSnapshot(BaseModel):
    warehouse_id: UUID
    warehouse_name: str
    location_id: UUID | None = None
    location_name: str | None = None
    on_hand_quantity: Decimal
    reserved_quantity: Decimal
    available_quantity: Decimal


class ProductListItemResponse(BaseModel):
    id: UUID
    name: str
    sku: str
    barcode: str | None = None
    category_id: UUID | None = None
    category_name: str | None = None
    unit_of_measure: str
    initial_stock: Decimal
    reorder_threshold: Decimal
    standard_cost: Decimal
    is_active: bool
    total_on_hand_quantity: Decimal
    total_available_quantity: Decimal
    stock_by_location: list[ProductStockSnapshot]


class ProductUpsertRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=80)
    barcode: str | None = Field(default=None, max_length=120)
    category_id: UUID | None = None
    unit_of_measure: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=2000)
    initial_stock: Decimal = Field(default=0, ge=0)
    reorder_threshold: Decimal = Field(default=0, ge=0)
    standard_cost: Decimal = Field(default=0, ge=0)
    is_active: bool = True
