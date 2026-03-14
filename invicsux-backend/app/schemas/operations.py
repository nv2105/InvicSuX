from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import DocumentStatus, StockDocumentType


class ReceiptLineInput(BaseModel):
    product_id: UUID
    quantity_received: Decimal = Field(gt=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)


class DeliveryLineInput(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0)


class TransferLineInput(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0)


class AdjustmentLineInput(BaseModel):
    product_id: UUID
    counted_quantity: Decimal = Field(ge=0)


class ReceiptUpsertRequest(BaseModel):
    supplier_id: UUID | None = None
    warehouse_id: UUID
    location_id: UUID | None = None
    scheduled_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)
    responsible_user_id: UUID | None = None
    lines: list[ReceiptLineInput]

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, value: list[ReceiptLineInput]) -> list[ReceiptLineInput]:
        if not value:
            raise ValueError('At least one line is required.')
        return value


class DeliveryOrderUpsertRequest(BaseModel):
    contact_id: UUID | None = None
    warehouse_id: UUID
    location_id: UUID | None = None
    scheduled_date: date | None = None
    delivery_address: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)
    responsible_user_id: UUID | None = None
    lines: list[DeliveryLineInput]

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, value: list[DeliveryLineInput]) -> list[DeliveryLineInput]:
        if not value:
            raise ValueError('At least one line is required.')
        return value


class InternalTransferUpsertRequest(BaseModel):
    source_warehouse_id: UUID
    source_location_id: UUID | None = None
    destination_warehouse_id: UUID
    destination_location_id: UUID | None = None
    scheduled_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)
    responsible_user_id: UUID | None = None
    lines: list[TransferLineInput]

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, value: list[TransferLineInput]) -> list[TransferLineInput]:
        if not value:
            raise ValueError('At least one line is required.')
        return value


class InventoryAdjustmentUpsertRequest(BaseModel):
    warehouse_id: UUID
    location_id: UUID | None = None
    scheduled_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)
    responsible_user_id: UUID | None = None
    lines: list[AdjustmentLineInput]

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, value: list[AdjustmentLineInput]) -> list[AdjustmentLineInput]:
        if not value:
            raise ValueError('At least one line is required.')
        return value


class OperationFilters(BaseModel):
    status: DocumentStatus | None = None
    warehouse_id: UUID | None = None
    location_id: UUID | None = None
    search: str | None = None


class ProductSnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: UUID
    sku: str
    product_name: str


class ReceiptLineResponse(ProductSnapshot):
    id: UUID
    quantity_received: Decimal
    unit_cost: Decimal | None = None


class DeliveryLineResponse(ProductSnapshot):
    id: UUID
    quantity: Decimal


class TransferLineResponse(ProductSnapshot):
    id: UUID
    quantity: Decimal


class AdjustmentLineResponse(ProductSnapshot):
    id: UUID
    counted_quantity: Decimal
    system_quantity_snapshot: Decimal
    difference_quantity: Decimal


class OperationDocumentSummary(BaseModel):
    id: UUID
    reference: str
    status: DocumentStatus
    scheduled_date: date | None = None
    warehouse_id: UUID | None = None
    warehouse_name: str | None = None
    location_id: UUID | None = None
    location_name: str | None = None
    contact_id: UUID | None = None
    contact_name: str | None = None
    responsible_user_id: UUID | None = None
    notes: str | None = None
    total_lines: int
    total_quantity: Decimal
    created_at: datetime
    updated_at: datetime


class ReceiptDetailResponse(OperationDocumentSummary):
    supplier_id: UUID | None = None
    supplier_name: str | None = None
    validated_at: datetime | None = None
    canceled_at: datetime | None = None
    lines: list[ReceiptLineResponse]


class DeliveryOrderDetailResponse(OperationDocumentSummary):
    delivery_address: str | None = None
    validated_at: datetime | None = None
    canceled_at: datetime | None = None
    lines: list[DeliveryLineResponse]


class InternalTransferDetailResponse(BaseModel):
    id: UUID
    reference: str
    status: DocumentStatus
    source_warehouse_id: UUID
    source_warehouse_name: str | None = None
    source_location_id: UUID | None = None
    source_location_name: str | None = None
    destination_warehouse_id: UUID
    destination_warehouse_name: str | None = None
    destination_location_id: UUID | None = None
    destination_location_name: str | None = None
    scheduled_date: date | None = None
    notes: str | None = None
    responsible_user_id: UUID | None = None
    total_lines: int
    total_quantity: Decimal
    validated_at: datetime | None = None
    canceled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    lines: list[TransferLineResponse]


class InventoryAdjustmentDetailResponse(OperationDocumentSummary):
    validated_at: datetime | None = None
    canceled_at: datetime | None = None
    lines: list[AdjustmentLineResponse]


class DashboardFilterParams(BaseModel):
    document_types: list[StockDocumentType] = []
    status: DocumentStatus | None = None
    warehouse_id: UUID | None = None
    location_id: UUID | None = None
    category_id: UUID | None = None


class OperationActionResponse(BaseModel):
    message: str
    status: DocumentStatus
