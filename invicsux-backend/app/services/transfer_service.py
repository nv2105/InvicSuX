from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.models.inventory import InternalTransfer, InternalTransferLine
from app.models.enums import DocumentStatus, StockDocumentType, StockMovementType
from app.schemas.operations import InternalTransferDetailResponse, InternalTransferUpsertRequest, OperationDocumentSummary, TransferLineInput, TransferLineResponse
from app.services.inventory_base import InventoryBaseService, InventoryConflictError, InventoryNotFoundError
from app.services.stock_service import StockService


class InternalTransferService(InventoryBaseService):
    def __init__(self, db, current_user):
        super().__init__(db, current_user)
        self.stock_service = StockService(db, current_user)

    async def list_documents(self, *, status=None, warehouse_id=None, search=None) -> list[OperationDocumentSummary]:
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        query = select(InternalTransfer).options(selectinload(InternalTransfer.lines)).order_by(InternalTransfer.created_at.desc())
        if not self.is_unrestricted():
            query = query.where(
                or_(
                    InternalTransfer.source_warehouse_id.in_(self.allowed_warehouse_ids),
                    InternalTransfer.destination_warehouse_id.in_(self.allowed_warehouse_ids),
                )
            )
        if status:
            query = query.where(InternalTransfer.status == status)
        if warehouse_id:
            query = query.where(or_(InternalTransfer.source_warehouse_id == warehouse_id, InternalTransfer.destination_warehouse_id == warehouse_id))
        if search:
            query = query.where(InternalTransfer.reference.ilike(f'%{search}%'))
        result = await self.db.execute(query)
        docs = result.scalars().unique().all()
        warehouse_map, location_map, _, _ = await self.lookup_names(
            [doc.source_warehouse_id for doc in docs] + [doc.destination_warehouse_id for doc in docs],
            [doc.source_location_id for doc in docs] + [doc.destination_location_id for doc in docs],
            [],
            [],
        )
        return [
            OperationDocumentSummary(
                id=doc.id,
                reference=doc.reference,
                status=doc.status,
                scheduled_date=doc.scheduled_date,
                warehouse_id=doc.source_warehouse_id,
                warehouse_name=warehouse_map.get(doc.source_warehouse_id).name if warehouse_map.get(doc.source_warehouse_id) else None,
                location_id=doc.source_location_id,
                location_name=location_map.get(doc.source_location_id).name if doc.source_location_id and location_map.get(doc.source_location_id) else None,
                contact_id=None,
                contact_name=warehouse_map.get(doc.destination_warehouse_id).name if warehouse_map.get(doc.destination_warehouse_id) else None,
                responsible_user_id=doc.responsible_user_id,
                notes=doc.notes,
                total_lines=len(doc.lines),
                total_quantity=sum((Decimal(line.quantity) for line in doc.lines), Decimal('0')),
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
            for doc in docs
        ]

    async def create_document(self, payload: InternalTransferUpsertRequest) -> InternalTransferDetailResponse:
        self.assert_warehouse_access(payload.source_warehouse_id, payload.destination_warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.source_location_id, payload.source_warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.destination_location_id, payload.destination_warehouse_id)
        if payload.source_warehouse_id == payload.destination_warehouse_id and payload.source_location_id == payload.destination_location_id:
            raise InventoryConflictError('Source and destination must be different.')
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        doc = InternalTransfer(
            reference=await self.generate_reference(InternalTransfer, payload.source_warehouse_id, 'TRF'),
            source_warehouse_id=payload.source_warehouse_id,
            source_location_id=payload.source_location_id,
            destination_warehouse_id=payload.destination_warehouse_id,
            destination_location_id=payload.destination_location_id,
            scheduled_date=payload.scheduled_date,
            notes=payload.notes,
            responsible_user_id=payload.responsible_user_id,
            created_by_id=self.current_user.id,
            status=DocumentStatus.DRAFT,
            lines=[InternalTransferLine(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in payload.lines],
        )
        self.db.add(doc)
        await self.log_event('TRANSFER_CREATED', 'TRANSFERS', f'Internal transfer {doc.reference} created.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def get_document(self, transfer_id: UUID) -> InternalTransferDetailResponse:
        return await self._build_detail(await self._get_document(transfer_id))

    async def update_document(self, transfer_id: UUID, payload: InternalTransferUpsertRequest) -> InternalTransferDetailResponse:
        doc = await self._get_document(transfer_id, for_update=True)
        if doc.status in {DocumentStatus.DONE, DocumentStatus.CANCELED}:
            raise InventoryConflictError('Completed or canceled transfers cannot be edited.')
        self.assert_warehouse_access(payload.source_warehouse_id, payload.destination_warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.source_location_id, payload.source_warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.destination_location_id, payload.destination_warehouse_id)
        if payload.source_warehouse_id == payload.destination_warehouse_id and payload.source_location_id == payload.destination_location_id:
            raise InventoryConflictError('Source and destination must be different.')
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        doc.source_warehouse_id = payload.source_warehouse_id
        doc.source_location_id = payload.source_location_id
        doc.destination_warehouse_id = payload.destination_warehouse_id
        doc.destination_location_id = payload.destination_location_id
        doc.scheduled_date = payload.scheduled_date
        doc.notes = payload.notes
        doc.responsible_user_id = payload.responsible_user_id
        doc.lines.clear()
        await self.db.flush()
        doc.lines = [InternalTransferLine(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in payload.lines]
        await self.log_event('TRANSFER_UPDATED', 'TRANSFERS', f'Internal transfer {doc.reference} updated.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def mark_ready(self, transfer_id: UUID) -> InternalTransferDetailResponse:
        doc = await self._get_document(transfer_id, for_update=True)
        if doc.status not in {DocumentStatus.DRAFT, DocumentStatus.WAITING, DocumentStatus.READY}:
            raise InventoryConflictError('This transfer cannot be marked ready.')
        availability = await self.stock_service.check_outgoing_availability(
            lines=[TransferLineInput(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in doc.lines],
            warehouse_id=doc.source_warehouse_id,
            location_id=doc.source_location_id,
        )
        doc.status = DocumentStatus.READY if availability.is_available else DocumentStatus.WAITING
        await self.log_event('TRANSFER_STATUS_REVIEWED', 'TRANSFERS', f'Internal transfer {doc.reference} status set to {doc.status.value}.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def validate(self, transfer_id: UUID) -> InternalTransferDetailResponse:
        doc = await self._get_document(transfer_id, for_update=True)
        if doc.status != DocumentStatus.READY:
            raise InventoryConflictError('Only ready transfers can be validated.')
        availability = await self.stock_service.check_outgoing_availability(
            lines=[TransferLineInput(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in doc.lines],
            warehouse_id=doc.source_warehouse_id,
            location_id=doc.source_location_id,
        )
        if not availability.is_available:
            doc.status = DocumentStatus.WAITING
            await self.db.commit()
            raise InventoryConflictError('Transfer moved back to WAITING because stock is insufficient.')
        now = datetime.now(UTC)
        for line in doc.lines:
            movement_group_id = uuid4()
            await self.stock_service.apply_movement(
                product_id=line.product_id,
                warehouse_id=doc.source_warehouse_id,
                location_id=doc.source_location_id,
                quantity_delta=-Decimal(line.quantity),
                movement_type=StockMovementType.TRANSFER_OUT,
                document_type=StockDocumentType.TRANSFER,
                document_id=doc.id,
                document_reference=doc.reference,
                movement_group_id=movement_group_id,
                from_warehouse_id=doc.source_warehouse_id,
                from_location_id=doc.source_location_id,
                to_warehouse_id=doc.destination_warehouse_id,
                to_location_id=doc.destination_location_id,
                notes=doc.notes,
                occurred_at=now,
            )
            await self.stock_service.apply_movement(
                product_id=line.product_id,
                warehouse_id=doc.destination_warehouse_id,
                location_id=doc.destination_location_id,
                quantity_delta=Decimal(line.quantity),
                movement_type=StockMovementType.TRANSFER_IN,
                document_type=StockDocumentType.TRANSFER,
                document_id=doc.id,
                document_reference=doc.reference,
                movement_group_id=movement_group_id,
                from_warehouse_id=doc.source_warehouse_id,
                from_location_id=doc.source_location_id,
                to_warehouse_id=doc.destination_warehouse_id,
                to_location_id=doc.destination_location_id,
                notes=doc.notes,
                occurred_at=now,
            )
        doc.status = DocumentStatus.DONE
        doc.validated_at = now
        doc.validated_by_id = self.current_user.id
        await self.log_event('TRANSFER_VALIDATED', 'TRANSFERS', f'Internal transfer {doc.reference} validated.')
        await self.db.commit()
        return await self.get_document(doc.id)

    async def cancel(self, transfer_id: UUID) -> InternalTransferDetailResponse:
        doc = await self._get_document(transfer_id, for_update=True)
        if doc.status == DocumentStatus.DONE:
            raise InventoryConflictError('Validated transfers cannot be canceled.')
        if doc.status != DocumentStatus.CANCELED:
            doc.status = DocumentStatus.CANCELED
            doc.canceled_at = datetime.now(UTC)
            doc.canceled_by_id = self.current_user.id
            await self.log_event('TRANSFER_CANCELED', 'TRANSFERS', f'Internal transfer {doc.reference} canceled.')
            await self.db.commit()
        return await self.get_document(doc.id)

    async def _get_document(self, transfer_id: UUID, for_update: bool = False) -> InternalTransfer:
        query = select(InternalTransfer).options(selectinload(InternalTransfer.lines)).where(InternalTransfer.id == transfer_id)
        if for_update:
            query = query.with_for_update()
        if not self.is_unrestricted():
            query = query.where(or_(InternalTransfer.source_warehouse_id.in_(self.allowed_warehouse_ids), InternalTransfer.destination_warehouse_id.in_(self.allowed_warehouse_ids)))
        result = await self.db.execute(query)
        doc = result.scalar_one_or_none()
        if doc is None:
            raise InventoryNotFoundError('Internal transfer not found.')
        return doc

    async def _build_detail(self, doc: InternalTransfer) -> InternalTransferDetailResponse:
        warehouse_map, location_map, _, product_map = await self.lookup_names(
            [doc.source_warehouse_id, doc.destination_warehouse_id],
            [doc.source_location_id, doc.destination_location_id],
            [],
            [line.product_id for line in doc.lines],
        )
        return InternalTransferDetailResponse(
            id=doc.id,
            reference=doc.reference,
            status=doc.status,
            source_warehouse_id=doc.source_warehouse_id,
            source_warehouse_name=warehouse_map.get(doc.source_warehouse_id).name if warehouse_map.get(doc.source_warehouse_id) else None,
            source_location_id=doc.source_location_id,
            source_location_name=location_map.get(doc.source_location_id).name if doc.source_location_id and location_map.get(doc.source_location_id) else None,
            destination_warehouse_id=doc.destination_warehouse_id,
            destination_warehouse_name=warehouse_map.get(doc.destination_warehouse_id).name if warehouse_map.get(doc.destination_warehouse_id) else None,
            destination_location_id=doc.destination_location_id,
            destination_location_name=location_map.get(doc.destination_location_id).name if doc.destination_location_id and location_map.get(doc.destination_location_id) else None,
            scheduled_date=doc.scheduled_date,
            notes=doc.notes,
            responsible_user_id=doc.responsible_user_id,
            total_lines=len(doc.lines),
            total_quantity=sum((Decimal(line.quantity) for line in doc.lines), Decimal('0')),
            validated_at=doc.validated_at,
            canceled_at=doc.canceled_at,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
            lines=[
                TransferLineResponse(
                    id=line.id,
                    product_id=line.product_id,
                    sku=product_map[line.product_id].sku,
                    product_name=product_map[line.product_id].name,
                    quantity=Decimal(line.quantity),
                )
                for line in doc.lines
            ],
        )
