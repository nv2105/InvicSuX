from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.models.inventory import Contact, Receipt, ReceiptLine
from app.models.enums import DocumentStatus, StockDocumentType, StockMovementType
from app.schemas.operations import OperationDocumentSummary, ReceiptDetailResponse, ReceiptLineResponse, ReceiptUpsertRequest
from app.services.inventory_base import InventoryBaseService, InventoryConflictError, InventoryNotFoundError
from app.services.stock_service import StockService


class ReceiptService(InventoryBaseService):
    def __init__(self, db, current_user):
        super().__init__(db, current_user)
        self.stock_service = StockService(db, current_user)

    async def list_documents(self, *, status=None, warehouse_id=None, location_id=None, search=None) -> list[OperationDocumentSummary]:
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        query = select(Receipt).options(selectinload(Receipt.lines)).order_by(Receipt.created_at.desc())
        if not self.is_unrestricted():
            query = query.where(Receipt.warehouse_id.in_(self.allowed_warehouse_ids))
        if status:
            query = query.where(Receipt.status == status)
        if warehouse_id:
            query = query.where(Receipt.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(Receipt.location_id == location_id)
        if search:
            query = query.outerjoin(Contact, Receipt.supplier_id == Contact.id).where(
                or_(Receipt.reference.ilike(f'%{search}%'), Contact.name.ilike(f'%{search}%'))
            )
        result = await self.db.execute(query)
        receipts = result.scalars().unique().all()
        warehouse_map, location_map, contact_map, _ = await self.lookup_names(
            [item.warehouse_id for item in receipts],
            [item.location_id for item in receipts],
            [item.supplier_id for item in receipts],
            [],
        )
        return [
            OperationDocumentSummary(
                id=item.id,
                reference=item.reference,
                status=item.status,
                scheduled_date=item.scheduled_date,
                warehouse_id=item.warehouse_id,
                warehouse_name=warehouse_map.get(item.warehouse_id).name if warehouse_map.get(item.warehouse_id) else None,
                location_id=item.location_id,
                location_name=location_map.get(item.location_id).name if item.location_id and location_map.get(item.location_id) else None,
                contact_id=item.supplier_id,
                contact_name=contact_map.get(item.supplier_id).name if item.supplier_id and contact_map.get(item.supplier_id) else None,
                responsible_user_id=item.responsible_user_id,
                notes=item.notes,
                total_lines=len(item.lines),
                total_quantity=sum((Decimal(line.quantity_received) for line in item.lines), Decimal('0')),
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in receipts
        ]

    async def create_document(self, payload: ReceiptUpsertRequest) -> ReceiptDetailResponse:
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        await self.get_contact(payload.supplier_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        products = await self.get_product_map([line.product_id for line in payload.lines])
        receipt = Receipt(
            reference=await self.generate_reference(Receipt, payload.warehouse_id, 'IN'),
            supplier_id=payload.supplier_id,
            warehouse_id=payload.warehouse_id,
            location_id=payload.location_id,
            scheduled_date=payload.scheduled_date,
            notes=payload.notes,
            responsible_user_id=payload.responsible_user_id,
            created_by_id=self.current_user.id,
            status=DocumentStatus.DRAFT,
            lines=[
                ReceiptLine(
                    product_id=line.product_id,
                    quantity_received=Decimal(line.quantity_received),
                    unit_cost=Decimal(line.unit_cost) if line.unit_cost is not None else Decimal(products[line.product_id].standard_cost or 0),
                )
                for line in payload.lines
            ],
        )
        self.db.add(receipt)
        await self.log_event('RECEIPT_CREATED', 'RECEIPTS', f'Receipt {receipt.reference} created.')
        await self.db.commit()
        return await self.get_document(receipt.id)

    async def get_document(self, receipt_id: UUID) -> ReceiptDetailResponse:
        receipt = await self._get_receipt(receipt_id)
        return await self._build_detail(receipt)

    async def update_document(self, receipt_id: UUID, payload: ReceiptUpsertRequest) -> ReceiptDetailResponse:
        receipt = await self._get_receipt(receipt_id, for_update=True)
        if receipt.status in {DocumentStatus.DONE, DocumentStatus.CANCELED}:
            raise InventoryConflictError('Completed or canceled receipts cannot be edited.')
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        await self.get_contact(payload.supplier_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        products = await self.get_product_map([line.product_id for line in payload.lines])
        receipt.supplier_id = payload.supplier_id
        receipt.warehouse_id = payload.warehouse_id
        receipt.location_id = payload.location_id
        receipt.scheduled_date = payload.scheduled_date
        receipt.notes = payload.notes
        receipt.responsible_user_id = payload.responsible_user_id
        receipt.lines.clear()
        await self.db.flush()
        receipt.lines = [
            ReceiptLine(
                product_id=line.product_id,
                quantity_received=Decimal(line.quantity_received),
                unit_cost=Decimal(line.unit_cost) if line.unit_cost is not None else Decimal(products[line.product_id].standard_cost or 0),
            )
            for line in payload.lines
        ]
        await self.log_event('RECEIPT_UPDATED', 'RECEIPTS', f'Receipt {receipt.reference} updated.')
        await self.db.commit()
        return await self.get_document(receipt.id)

    async def mark_ready(self, receipt_id: UUID) -> ReceiptDetailResponse:
        receipt = await self._get_receipt(receipt_id, for_update=True)
        if receipt.status not in {DocumentStatus.DRAFT, DocumentStatus.WAITING}:
            raise InventoryConflictError('Only draft or waiting receipts can be marked ready.')
        receipt.status = DocumentStatus.READY
        await self.log_event('RECEIPT_MARKED_READY', 'RECEIPTS', f'Receipt {receipt.reference} marked ready.')
        await self.db.commit()
        return await self.get_document(receipt.id)

    async def validate(self, receipt_id: UUID) -> ReceiptDetailResponse:
        receipt = await self._get_receipt(receipt_id, for_update=True)
        if receipt.status != DocumentStatus.READY:
            raise InventoryConflictError('Only ready receipts can be validated.')
        now = datetime.now(UTC)
        for line in receipt.lines:
            await self.stock_service.apply_movement(
                product_id=line.product_id,
                warehouse_id=receipt.warehouse_id,
                location_id=receipt.location_id,
                quantity_delta=Decimal(line.quantity_received),
                movement_type=StockMovementType.RECEIPT,
                document_type=StockDocumentType.RECEIPT,
                document_id=receipt.id,
                document_reference=receipt.reference,
                unit_cost=Decimal(line.unit_cost) if line.unit_cost is not None else None,
                notes=receipt.notes,
                occurred_at=now,
                to_warehouse_id=receipt.warehouse_id,
                to_location_id=receipt.location_id,
            )
        receipt.status = DocumentStatus.DONE
        receipt.validated_at = now
        receipt.validated_by_id = self.current_user.id
        await self.log_event('RECEIPT_VALIDATED', 'RECEIPTS', f'Receipt {receipt.reference} validated.')
        await self.db.commit()
        return await self.get_document(receipt.id)

    async def cancel(self, receipt_id: UUID) -> ReceiptDetailResponse:
        receipt = await self._get_receipt(receipt_id, for_update=True)
        if receipt.status == DocumentStatus.DONE:
            raise InventoryConflictError('Validated receipts cannot be canceled.')
        if receipt.status != DocumentStatus.CANCELED:
            receipt.status = DocumentStatus.CANCELED
            receipt.canceled_at = datetime.now(UTC)
            receipt.canceled_by_id = self.current_user.id
            await self.log_event('RECEIPT_CANCELED', 'RECEIPTS', f'Receipt {receipt.reference} canceled.')
            await self.db.commit()
        return await self.get_document(receipt.id)

    async def _get_receipt(self, receipt_id: UUID, for_update: bool = False) -> Receipt:
        query = select(Receipt).options(selectinload(Receipt.lines)).where(Receipt.id == receipt_id)
        if for_update:
            query = query.with_for_update()
        if not self.is_unrestricted():
            query = query.where(Receipt.warehouse_id.in_(self.allowed_warehouse_ids))
        result = await self.db.execute(query)
        receipt = result.scalar_one_or_none()
        if receipt is None:
            raise InventoryNotFoundError('Receipt not found.')
        return receipt

    async def _build_detail(self, receipt: Receipt) -> ReceiptDetailResponse:
        warehouse_map, location_map, contact_map, product_map = await self.lookup_names(
            [receipt.warehouse_id],
            [receipt.location_id],
            [receipt.supplier_id],
            [line.product_id for line in receipt.lines],
        )
        warehouse = warehouse_map.get(receipt.warehouse_id)
        location = location_map.get(receipt.location_id) if receipt.location_id else None
        supplier = contact_map.get(receipt.supplier_id) if receipt.supplier_id else None
        return ReceiptDetailResponse(
            id=receipt.id,
            reference=receipt.reference,
            status=receipt.status,
            scheduled_date=receipt.scheduled_date,
            warehouse_id=receipt.warehouse_id,
            warehouse_name=warehouse.name if warehouse else None,
            location_id=receipt.location_id,
            location_name=location.name if location else None,
            contact_id=receipt.supplier_id,
            contact_name=supplier.name if supplier else None,
            supplier_id=receipt.supplier_id,
            supplier_name=supplier.name if supplier else None,
            responsible_user_id=receipt.responsible_user_id,
            notes=receipt.notes,
            total_lines=len(receipt.lines),
            total_quantity=sum((Decimal(line.quantity_received) for line in receipt.lines), Decimal('0')),
            created_at=receipt.created_at,
            updated_at=receipt.updated_at,
            validated_at=receipt.validated_at,
            canceled_at=receipt.canceled_at,
            lines=[
                ReceiptLineResponse(
                    id=line.id,
                    product_id=line.product_id,
                    sku=product_map[line.product_id].sku,
                    product_name=product_map[line.product_id].name,
                    quantity_received=Decimal(line.quantity_received),
                    unit_cost=Decimal(line.unit_cost) if line.unit_cost is not None else None,
                )
                for line in receipt.lines
            ],
        )
