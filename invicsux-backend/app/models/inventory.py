from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import (
    ContactType,
    DocumentStatus,
    LocationType,
    StockDocumentType,
    StockMovementType,
    WarehouseStatus,
)


class Warehouse(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'warehouses'

    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True, index=True)
    short_code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(Text)
    status: Mapped[WarehouseStatus] = mapped_column(
        SQLEnum(WarehouseStatus, name='warehouse_status'),
        nullable=False,
        default=WarehouseStatus.ACTIVE,
        server_default=WarehouseStatus.ACTIVE.value,
        index=True,
    )

    locations = relationship('Location', back_populates='warehouse', cascade='all, delete-orphan')
    stock_balances = relationship('StockBalance', back_populates='warehouse')
    user_assignments = relationship('UserWarehouse', back_populates='warehouse', cascade='all, delete-orphan')


class Location(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'locations'
    __table_args__ = (
        UniqueConstraint('warehouse_id', 'name', name='uq_locations_warehouse_name'),
        UniqueConstraint('warehouse_id', 'short_code', name='uq_locations_warehouse_short_code'),
        Index('ix_locations_type_active', 'location_type', 'is_active'),
    )

    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    short_code: Mapped[str] = mapped_column(String(30), nullable=False)
    location_type: Mapped[LocationType] = mapped_column(
        SQLEnum(LocationType, name='location_type'),
        nullable=False,
        default=LocationType.ZONE,
        server_default=LocationType.ZONE.value,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    warehouse: Mapped[Warehouse] = relationship(back_populates='locations')
    stock_balances = relationship('StockBalance', back_populates='location')


class ProductCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'product_categories'

    code: Mapped[str | None] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)

    products = relationship('Product', back_populates='category')


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'products'
    __table_args__ = (Index('ix_products_category_active', 'category_id', 'is_active'),)

    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    barcode: Mapped[str | None] = mapped_column(String(120), unique=True)
    category_id: Mapped[UUID | None] = mapped_column(ForeignKey('product_categories.id', ondelete='SET NULL'), index=True)
    unit_of_measure: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    initial_stock: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0, server_default='0')
    reorder_threshold: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0, server_default='0')
    standard_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0, server_default='0')
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')

    category = relationship('ProductCategory', back_populates='products')
    stock_balances = relationship('StockBalance', back_populates='product')


class Contact(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'contacts'
    __table_args__ = (Index('ix_contacts_type_name', 'contact_type', 'name'),)

    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    contact_type: Mapped[ContactType] = mapped_column(SQLEnum(ContactType, name='contact_type'), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(25))
    address: Mapped[str | None] = mapped_column(Text)


class UserWarehouse(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'user_warehouses'
    __table_args__ = (UniqueConstraint('user_id', 'warehouse_id', name='uq_user_warehouses_user_warehouse'),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False, index=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default='false')

    user = relationship('User', back_populates='warehouse_assignments')
    warehouse: Mapped[Warehouse] = relationship(back_populates='user_assignments')


class StockBalance(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'stock_balances'
    __table_args__ = (
        UniqueConstraint('product_id', 'warehouse_id', 'location_id', name='uq_stock_balances_scope'),
        CheckConstraint('on_hand_quantity >= 0', name='ck_stock_balances_on_hand_non_negative'),
        CheckConstraint('reserved_quantity >= 0', name='ck_stock_balances_reserved_non_negative'),
        CheckConstraint('reserved_quantity <= on_hand_quantity', name='ck_stock_balances_reserved_lte_on_hand'),
        Index('ix_stock_balances_product_warehouse', 'product_id', 'warehouse_id'),
        Index('ix_stock_balances_warehouse_location', 'warehouse_id', 'location_id'),
    )

    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False, index=True)
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='CASCADE'), index=True)
    on_hand_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0, server_default='0')
    reserved_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0, server_default='0')
    reorder_threshold: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    product: Mapped[Product] = relationship(back_populates='stock_balances')
    warehouse: Mapped[Warehouse] = relationship(back_populates='stock_balances')
    location: Mapped[Location | None] = relationship(back_populates='stock_balances')

    @property
    def available_quantity(self) -> Decimal:
        return (self.on_hand_quantity or Decimal('0')) - (self.reserved_quantity or Decimal('0'))


class StockLedger(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'stock_ledger'
    __table_args__ = (
        CheckConstraint('quantity_delta <> 0', name='ck_stock_ledger_quantity_delta_non_zero'),
        CheckConstraint('balance_after >= 0', name='ck_stock_ledger_balance_after_non_negative'),
        Index('ix_stock_ledger_product_warehouse_created', 'product_id', 'warehouse_id', 'created_at'),
        Index('ix_stock_ledger_document_type_created', 'document_type', 'created_at'),
        Index('ix_stock_ledger_movement_group_id', 'movement_group_id'),
    )

    movement_group_id: Mapped[UUID] = mapped_column(nullable=False, default=uuid4)
    movement_type: Mapped[StockMovementType] = mapped_column(
        SQLEnum(StockMovementType, name='stock_movement_type'),
        nullable=False,
        index=True,
    )
    document_type: Mapped[StockDocumentType] = mapped_column(
        SQLEnum(StockDocumentType, name='stock_document_type'),
        nullable=False,
        index=True,
    )
    document_id: Mapped[UUID | None] = mapped_column(index=True)
    document_reference: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), nullable=False, index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    from_warehouse_id: Mapped[UUID | None] = mapped_column(ForeignKey('warehouses.id', ondelete='SET NULL'))
    from_location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'))
    to_warehouse_id: Mapped[UUID | None] = mapped_column(ForeignKey('warehouses.id', ondelete='SET NULL'))
    to_location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'))
    quantity_delta: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    notes: Mapped[str | None] = mapped_column(Text)


class Receipt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'receipts'
    __table_args__ = (
        Index('ix_receipts_status_warehouse', 'status', 'warehouse_id'),
        Index('ix_receipts_schedule_status', 'scheduled_date', 'status'),
    )

    reference: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    supplier_id: Mapped[UUID | None] = mapped_column(ForeignKey('contacts.id', ondelete='SET NULL'), index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    status: Mapped[DocumentStatus] = mapped_column(
        SQLEnum(DocumentStatus, name='document_status'),
        nullable=False,
        default=DocumentStatus.DRAFT,
        server_default=DocumentStatus.DRAFT.value,
        index=True,
    )
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    responsible_user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    canceled_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lines = relationship('ReceiptLine', back_populates='receipt', cascade='all, delete-orphan')


class ReceiptLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'receipt_lines'
    __table_args__ = (
        CheckConstraint('quantity_received > 0', name='ck_receipt_lines_quantity_received_positive'),
        CheckConstraint('unit_cost IS NULL OR unit_cost >= 0', name='ck_receipt_lines_unit_cost_non_negative'),
        Index('ix_receipt_lines_receipt_product', 'receipt_id', 'product_id'),
    )

    receipt_id: Mapped[UUID] = mapped_column(ForeignKey('receipts.id', ondelete='CASCADE'), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), nullable=False, index=True)
    quantity_received: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    receipt: Mapped[Receipt] = relationship(back_populates='lines')


class DeliveryOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'delivery_orders'
    __table_args__ = (
        Index('ix_delivery_orders_status_warehouse', 'status', 'warehouse_id'),
        Index('ix_delivery_orders_schedule_status', 'scheduled_date', 'status'),
    )

    reference: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    contact_id: Mapped[UUID | None] = mapped_column(ForeignKey('contacts.id', ondelete='SET NULL'), index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    status: Mapped[DocumentStatus] = mapped_column(
        SQLEnum(DocumentStatus, name='document_status', create_type=False),
        nullable=False,
        default=DocumentStatus.DRAFT,
        server_default=DocumentStatus.DRAFT.value,
        index=True,
    )
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    delivery_address: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    responsible_user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    canceled_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lines = relationship('DeliveryLine', back_populates='delivery_order', cascade='all, delete-orphan')


class DeliveryLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'delivery_lines'
    __table_args__ = (
        CheckConstraint('quantity > 0', name='ck_delivery_lines_quantity_positive'),
        Index('ix_delivery_lines_delivery_product', 'delivery_order_id', 'product_id'),
    )

    delivery_order_id: Mapped[UUID] = mapped_column(ForeignKey('delivery_orders.id', ondelete='CASCADE'), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    delivery_order: Mapped[DeliveryOrder] = relationship(back_populates='lines')


class InternalTransfer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'internal_transfers'
    __table_args__ = (
        Index('ix_internal_transfers_status_source', 'status', 'source_warehouse_id'),
        Index('ix_internal_transfers_schedule_status', 'scheduled_date', 'status'),
    )

    reference: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    source_warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    source_location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    destination_warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    destination_location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    status: Mapped[DocumentStatus] = mapped_column(
        SQLEnum(DocumentStatus, name='document_status', create_type=False),
        nullable=False,
        default=DocumentStatus.DRAFT,
        server_default=DocumentStatus.DRAFT.value,
        index=True,
    )
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    responsible_user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    canceled_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lines = relationship('InternalTransferLine', back_populates='transfer', cascade='all, delete-orphan')


class InternalTransferLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'internal_transfer_lines'
    __table_args__ = (
        CheckConstraint('quantity > 0', name='ck_internal_transfer_lines_quantity_positive'),
        Index('ix_transfer_lines_transfer_product', 'transfer_id', 'product_id'),
    )

    transfer_id: Mapped[UUID] = mapped_column(ForeignKey('internal_transfers.id', ondelete='CASCADE'), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    transfer: Mapped[InternalTransfer] = relationship(back_populates='lines')


class InventoryAdjustment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'inventory_adjustments'
    __table_args__ = (
        Index('ix_inventory_adjustments_status_warehouse', 'status', 'warehouse_id'),
        Index('ix_inventory_adjustments_schedule_status', 'scheduled_date', 'status'),
    )

    reference: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey('warehouses.id', ondelete='RESTRICT'), nullable=False, index=True)
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey('locations.id', ondelete='SET NULL'), index=True)
    status: Mapped[DocumentStatus] = mapped_column(
        SQLEnum(DocumentStatus, name='document_status', create_type=False),
        nullable=False,
        default=DocumentStatus.DRAFT,
        server_default=DocumentStatus.DRAFT.value,
        index=True,
    )
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    responsible_user_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    canceled_by_id: Mapped[UUID | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lines = relationship('InventoryAdjustmentLine', back_populates='adjustment', cascade='all, delete-orphan')


class InventoryAdjustmentLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = 'inventory_adjustment_lines'
    __table_args__ = (
        CheckConstraint('counted_quantity >= 0', name='ck_inventory_adjustment_lines_counted_quantity_non_negative'),
        Index('ix_adjustment_lines_adjustment_product', 'adjustment_id', 'product_id'),
    )

    adjustment_id: Mapped[UUID] = mapped_column(ForeignKey('inventory_adjustments.id', ondelete='CASCADE'), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), nullable=False, index=True)
    counted_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    system_quantity_snapshot: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    difference_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    adjustment: Mapped[InventoryAdjustment] = relationship(back_populates='lines')
