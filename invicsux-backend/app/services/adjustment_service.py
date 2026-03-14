from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.inventory import InventoryAdjustment, InventoryAdjustmentLine
from app.models.enums import DocumentStatus, StockDocumentType, StockMovementType
from app.schemas.operations import AdjustmentLineResponse, InventoryAdjustmentDetailResponse, InventoryAdjustmentUpsertRequest, OperationDocumentSummary
from app.services.inventory_base import InventoryBaseService, InventoryConflictError, InventoryNotFoundError
from app.services.stock_service import StockService


class InventoryAdjustmentService(InventoryBaseService):
    def __init__(self, db, current_user):
        super().__init__(db, current_user)
        self.stock_service = StockService(db, current_user)

    async def list_documents(self, *, status=None, warehouse_id=None, location_id=None, search=None) -> list[OperationDocumentSummary]:
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        query = select(InventoryAdjustment).options(selectinload(InventoryAdjustment.lines)).order_by(InventoryAdjustment.created_at.desc())
        if not self.is_unrestricted():
            query = query.where(InventoryAdjustment.warehouse_id.in_(self.allowed_warehouse_ids))
        if status:
            query = query.where(InventoryAdjustment.status == status)
        if warehouse_id:
            query = query.where(InventoryAdjustment.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(InventoryAdjustment.location_id == location_id)
        if search:
            query = query.where(InventoryAdjustment.reference.ilike(f'%{search}%'))
        result = await self.db.execute(query)
        docs = result.scalars().unique().all()
        warehouse_map, location_map, _, _ = await self.lookup_names(
            [doc.warehouse_id for doc in docs],
            [doc.location_id for doc in docs],
            [],
            [],
        )
        return [
            OperationDocumentSummary(
                id=doc.id,
                reference=doc.reference,
                status=doc.status,
                scheduled_date=doc.scheduled_date,
                warehouse_id=doc.warehouse_id,
                warehouse_name=warehouse_map.get(doc.warehouse_id).name if warehouse_map.get(doc.warehouse_id) else None,
                location_id=doc.location_id,
                location_name=location_map.get(doc.location_id).name if doc.location_id and location_map.get(doc.location_id) else None,
                contact_id=None,
                contact_name=None,
                responsible_user_id=doc.responsible_user_id,
                notes=doc.notes,
                total_lines=len(doc.lines),
                total_quantity=sum((Decimal(line.counted_quantity) for line in doc.lines), Decimal('0')),
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
            for doc in docs
        ]

    async def create_document(self, payload: InventoryAdjustmentUpsertRequest) -> InventoryAdjustmentDetailResponse:
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        doc = InventoryAdjustment(
            reference=await self.generate_reference(InventoryAdjustment, payload.warehouse_id, 'ADJ'),
            warehouse_id=payload.warehouse_id,
            location_id=payload.location_id,
            scheduled_date=payload.scheduled_date,
            notes=payload.notes,
            responsible_user_id=payload.responsible_user_id,
            created_by_id=self.current_user.id,
            status=DocumentStatus.DRAFT,
            lines=[],
        )
        self.db.add(doc)
        await self.db.flush()
        doc.lines = await self._build_lines(payload.warehouse_id, payload.location_id, payload.lines)
        await self.log_event('ADJUSTMENT_CREATED', 'ADJUSTMENTS', f'Inventory adjustment {doc.reference} created.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def get_document(self, adjustment_id: UUID) -> InventoryAdjustmentDetailResponse:
        return await self._build_detail(await self._get_document(adjustment_id))

    async def update_document(self, adjustment_id: UUID, payload: InventoryAdjustmentUpsertRequest) -> InventoryAdjustmentDetailResponse:
        doc = await self._get_document(adjustment_id, for_update=True)
        if doc.status in {DocumentStatus.DONE, DocumentStatus.CANCELED}:
            raise InventoryConflictError('Completed or canceled adjustments cannot be edited.')
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        doc.warehouse_id = payload.warehouse_id
        doc.location_id = payload.location_id
        doc.scheduled_date = payload.scheduled_date
        doc.notes = payload.notes
        doc.responsible_user_id = payload.responsible_user_id
        doc.lines.clear()
        await self.db.flush()
        doc.lines = await self._build_lines(payload.warehouse_id, payload.location_id, payload.lines)
        await self.log_event('ADJUSTMENT_UPDATED', 'ADJUSTMENTS', f'Inventory adjustment {doc.reference} updated.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def mark_ready(self, adjustment_id: UUID) -> InventoryAdjustmentDetailResponse:
        doc = await self._get_document(adjustment_id, for_update=True)
        if doc.status not in {DocumentStatus.DRAFT, DocumentStatus.WAITING}:
            raise InventoryConflictError('This adjustment cannot be marked ready.')
        doc.status = DocumentStatus.READY
        await self.log_event('ADJUSTMENT_MARKED_READY', 'ADJUSTMENTS', f'Inventory adjustment {doc.reference} marked ready.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def validate(self, adjustment_id: UUID) -> InventoryAdjustmentDetailResponse:
        doc = await self._get_document(adjustment_id, for_update=True)
        if doc.status != DocumentStatus.READY:
            raise InventoryConflictError('Only ready adjustments can be validated.')
        now = datetime.now(UTC)
        for line in doc.lines:
            balance = await self.stock_service.get_balance(
                product_id=line.product_id,
                warehouse_id=doc.warehouse_id,
                location_id=doc.location_id,
                for_update=True,
                create_if_missing=True,
            )
            current_on_hand = Decimal(balance.on_hand_quantity or 0) if balance else Decimal('0')
            delta = Decimal(line.counted_quantity) - current_on_hand
            line.system_quantity_snapshot = current_on_hand
            line.difference_quantity = delta
            if delta == 0:
                continue
            movement_type = StockMovementType.ADJUSTMENT_GAIN if delta > 0 else StockMovementType.ADJUSTMENT_LOSS
            await self.stock_service.apply_movement(
                product_id=line.product_id,
                warehouse_id=doc.warehouse_id,
                location_id=doc.location_id,
                quantity_delta=delta,
                movement_type=movement_type,
                document_type=StockDocumentType.ADJUSTMENT,
                document_id=doc.id,
                document_reference=doc.reference,
                notes=doc.notes,
                occurred_at=now,
                from_warehouse_id=doc.warehouse_id if delta < 0 else None,
                from_location_id=doc.location_id if delta < 0 else None,
                to_warehouse_id=doc.warehouse_id if delta > 0 else None,
                to_location_id=doc.location_id if delta > 0 else None,
            )
        doc.status = DocumentStatus.DONE
        doc.validated_at = now
        doc.validated_by_id = self.current_user.id
        await self.log_event('ADJUSTMENT_VALIDATED', 'ADJUSTMENTS', f'Inventory adjustment {doc.reference} validated.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def cancel(self, adjustment_id: UUID) -> InventoryAdjustmentDetailResponse:
        doc = await self._get_document(adjustment_id, for_update=True)
        if doc.status == DocumentStatus.DONE:
            raise InventoryConflictError('Validated adjustments cannot be canceled.')
        if doc.status != DocumentStatus.CANCELED:
            doc.status = DocumentStatus.CANCELED
            doc.canceled_at = datetime.now(UTC)
            doc.canceled_by_id = self.current_user.id
            await self.log_event('ADJUSTMENT_CANCELED', 'ADJUSTMENTS', f'Inventory adjustment {doc.reference} canceled.')
            await self.db.commit()
        return await self.get_document(doc.id)

    async def _build_lines(self, warehouse_id, location_id, input_lines):
        built = []
        for line in input_lines:
            balance = await self.stock_service.get_balance(product_id=line.product_id, warehouse_id=warehouse_id, location_id=location_id)
            system_quantity = Decimal(balance.on_hand_quantity or 0) if balance else Decimal('0')
            counted = Decimal(line.counted_quantity)
            built.append(
                InventoryAdjustmentLine(
                    product_id=line.product_id,
                    counted_quantity=counted,
                    system_quantity_snapshot=system_quantity,
                    difference_quantity=counted - system_quantity,
                )
            )
        return built

    async def _get_document(self, adjustment_id: UUID, for_update: bool = False) -> InventoryAdjustment:
        query = select(InventoryAdjustment).options(selectinload(InventoryAdjustment.lines)).where(InventoryAdjustment.id == adjustment_id)
        if for_update:
            query = query.with_for_update()
        if not self.is_unrestricted():
            query = query.where(InventoryAdjustment.warehouse_id.in_(self.allowed_warehouse_ids))
        result = await self.db.execute(query)
        doc = result.scalar_one_or_none()
        if doc is None:
            raise InventoryNotFoundError('Inventory adjustment not found.')
        return doc

    async def _build_detail(self, doc: InventoryAdjustment) -> InventoryAdjustmentDetailResponse:
        warehouse_map, location_map, _, product_map = await self.lookup_names(
            [doc.warehouse_id],
            [doc.location_id],
            [],
            [line.product_id for line in doc.lines],
        )
        warehouse = warehouse_map.get(doc.warehouse_id)
        location = location_map.get(doc.location_id) if doc.location_id else None
        return InventoryAdjustmentDetailResponse(
            id=doc.id,
            reference=doc.reference,
            status=doc.status,
            scheduled_date=doc.scheduled_date,
            warehouse_id=doc.warehouse_id,
            warehouse_name=warehouse.name if warehouse else None,
            location_id=doc.location_id,
            location_name=location.name if location else None,
            contact_id=None,
            contact_name=None,
            responsible_user_id=doc.responsible_user_id,
            notes=doc.notes,
            total_lines=len(doc.lines),
            total_quantity=sum((Decimal(line.counted_quantity) for line in doc.lines), Decimal('0')),
            created_at=doc.created_at,
            updated_at=doc.updated_at,
            validated_at=doc.validated_at,
            canceled_at=doc.canceled_at,
            lines=[
                AdjustmentLineResponse(
                    id=line.id,
                    product_id=line.product_id,
                    sku=product_map[line.product_id].sku,
                    product_name=product_map[line.product_id].name,
                    counted_quantity=Decimal(line.counted_quantity),
                    system_quantity_snapshot=Decimal(line.system_quantity_snapshot),
                    difference_quantity=Decimal(line.difference_quantity),
                )
                for line in doc.lines
            ],
        )
