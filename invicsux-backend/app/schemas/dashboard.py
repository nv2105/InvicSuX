from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import DocumentStatus, StockDocumentType, StockMovementType


class DashboardRecentMove(BaseModel):
    ledger_id: UUID
    occurred_at: datetime
    movement_type: StockMovementType
    document_type: StockDocumentType
    document_reference: str
    product_id: UUID
    product_name: str
    sku: str
    warehouse_id: UUID
    warehouse_name: str
    location_id: UUID | None = None
    location_name: str | None = None
    quantity_delta: Decimal


class DashboardStatusCount(BaseModel):
    document_type: StockDocumentType
    status: DocumentStatus
    total: int


class DashboardKpisResponse(BaseModel):
    total_products_in_stock: int
    total_on_hand_quantity: Decimal
    low_stock_items: int
    out_of_stock_items: int
    pending_receipts: int
    pending_deliveries: int
    internal_transfers_scheduled: int
    recent_moves: list[DashboardRecentMove]
    status_counts: list[DashboardStatusCount]
