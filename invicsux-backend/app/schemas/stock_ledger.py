from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import StockDocumentType, StockMovementType


class StockLedgerEntryResponse(BaseModel):
    id: UUID
    movement_group_id: UUID
    movement_type: StockMovementType
    document_type: StockDocumentType
    document_id: UUID | None = None
    document_reference: str
    product_id: UUID
    product_name: str | None = None
    sku: str | None = None
    warehouse_id: UUID
    warehouse_name: str | None = None
    location_id: UUID | None = None
    location_name: str | None = None
    from_warehouse_id: UUID | None = None
    from_warehouse_name: str | None = None
    from_location_id: UUID | None = None
    from_location_name: str | None = None
    to_warehouse_id: UUID | None = None
    to_warehouse_name: str | None = None
    to_location_id: UUID | None = None
    to_location_name: str | None = None
    quantity_delta: Decimal
    balance_after: Decimal
    unit_cost: Decimal | None = None
    occurred_at: datetime
    created_at: datetime
    notes: str | None = None


class StockLedgerFilters(BaseModel):
    document_type: StockDocumentType | None = None
    movement_type: StockMovementType | None = None
    warehouse_id: UUID | None = None
    location_id: UUID | None = None
    product_id: UUID | None = None
    search: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
