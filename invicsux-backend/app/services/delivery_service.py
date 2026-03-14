from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.models.inventory import Contact, DeliveryLine, DeliveryOrder
from app.models.enums import DocumentStatus, StockDocumentType, StockMovementType
from app.schemas.operations import DeliveryLineInput, DeliveryLineResponse, DeliveryOrderDetailResponse, DeliveryOrderUpsertRequest, OperationDocumentSummary
from app.services.inventory_base import InventoryBaseService, InventoryConflictError, InventoryNotFoundError
from app.services.stock_service import StockService


class DeliveryOrderService(InventoryBaseService):
    def __init__(self, db, current_user):
        super().__init__(db, current_user)
        self.stock_service = StockService(db, current_user)

    async def list_documents(self, *, status=None, warehouse_id=None, location_id=None, search=None) -> list[OperationDocumentSummary]:
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        query = select(DeliveryOrder).options(selectinload(DeliveryOrder.lines)).order_by(DeliveryOrder.created_at.desc())
        if not self.is_unrestricted():
            query = query.where(DeliveryOrder.warehouse_id.in_(self.allowed_warehouse_ids))
        if status:
            query = query.where(DeliveryOrder.status == status)
        if warehouse_id:
            query = query.where(DeliveryOrder.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(DeliveryOrder.location_id == location_id)
        if search:
            query = query.outerjoin(Contact, DeliveryOrder.contact_id == Contact.id).where(
                or_(DeliveryOrder.reference.ilike(f'%{search}%'), Contact.name.ilike(f'%{search}%'))
            )
        result = await self.db.execute(query)
        items = result.scalars().unique().all()
        warehouse_map, location_map, contact_map, _ = await self.lookup_names(
            [item.warehouse_id for item in items],
            [item.location_id for item in items],
            [item.contact_id for item in items],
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
                contact_id=item.contact_id,
                contact_name=contact_map.get(item.contact_id).name if item.contact_id and contact_map.get(item.contact_id) else None,
                responsible_user_id=item.responsible_user_id,
                notes=item.notes,
                total_lines=len(item.lines),
                total_quantity=sum((Decimal(line.quantity) for line in item.lines), Decimal('0')),
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ]

    async def create_document(self, payload: DeliveryOrderUpsertRequest) -> DeliveryOrderDetailResponse:
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        await self.get_contact(payload.contact_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        document = DeliveryOrder(
            reference=await self.generate_reference(DeliveryOrder, payload.warehouse_id, 'OUT'),
            contact_id=payload.contact_id,
            warehouse_id=payload.warehouse_id,
            location_id=payload.location_id,
            scheduled_date=payload.scheduled_date,
            delivery_address=payload.delivery_address,
            notes=payload.notes,
            responsible_user_id=payload.responsible_user_id,
            created_by_id=self.current_user.id,
            status=DocumentStatus.DRAFT,
            lines=[DeliveryLine(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in payload.lines],
        )
        self.db.add(document)
        await self.log_event('DELIVERY_CREATED', 'DELIVERIES', f'Delivery order {document.reference} created.')
        await self.db.commit()
        return await self.get_document(document.id)

    async def get_document(self, delivery_id: UUID) -> DeliveryOrderDetailResponse:
        document = await self._get_document(delivery_id)
        return await self._build_detail(document)

    async def update_document(self, delivery_id: UUID, payload: DeliveryOrderUpsertRequest) -> DeliveryOrderDetailResponse:
        document = await self._get_document(delivery_id, for_update=True)
        if document.status in {DocumentStatus.DONE, DocumentStatus.CANCELED}:
            raise InventoryConflictError('Completed or canceled deliveries cannot be edited.')
        self.assert_warehouse_access(payload.warehouse_id)
        await self.ensure_location_belongs_to_warehouse(payload.location_id, payload.warehouse_id)
        await self.get_contact(payload.contact_id)
        self.ensure_unique_products(line.product_id for line in payload.lines)
        await self.get_product_map([line.product_id for line in payload.lines])
        document.contact_id = payload.contact_id
        document.warehouse_id = payload.warehouse_id
        document.location_id = payload.location_id
        document.scheduled_date = payload.scheduled_date
        document.delivery_address = payload.delivery_address
        document.notes = payload.notes
        document.responsible_user_id = payload.responsible_user_id
        document.lines.clear()
        await self.db.flush()
        document.lines = [DeliveryLine(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in payload.lines]
        await self.log_event('DELIVERY_UPDATED', 'DELIVERIES', f'Delivery order {document.reference} updated.')
        await self.db.commit()
        return await self.get_document(document.id)

    async def mark_ready(self, delivery_id: UUID) -> DeliveryOrderDetailResponse:
        document = await self._get_document(delivery_id, for_update=True)
        if document.status not in {DocumentStatus.DRAFT, DocumentStatus.WAITING, DocumentStatus.READY}:
            raise InventoryConflictError('This delivery order cannot be marked ready.')
        availability = await self.stock_service.check_outgoing_availability(
            lines=[DeliveryLineInput(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in document.lines],
            warehouse_id=document.warehouse_id,
            location_id=document.location_id,
        )
        document.status = DocumentStatus.READY if availability.is_available else DocumentStatus.WAITING
        await self.log_event('DELIVERY_STATUS_REVIEWED', 'DELIVERIES', f'Delivery order {document.reference} status set to {document.status.value}.')
        await self.db.commit()
        return await self.get_document(document.id)

    async def validate(self, delivery_id: UUID) -> DeliveryOrderDetailResponse:
        document = await self._get_document(delivery_id, for_update=True)
        if document.status != DocumentStatus.READY:
            raise InventoryConflictError('Only ready delivery orders can be validated.')
        availability = await self.stock_service.check_outgoing_availability(
            lines=[DeliveryLineInput(product_id=line.product_id, quantity=Decimal(line.quantity)) for line in document.lines],
            warehouse_id=document.warehouse_id,
            location_id=document.location_id,
        )
        if not availability.is_available:
            document.status = DocumentStatus.WAITING
            await self.db.commit()
            raise InventoryConflictError('Delivery order moved back to WAITING because stock is insufficient.')
        now = datetime.now(UTC)
        for line in document.lines:
            await self.stock_service.apply_movement(
                product_id=line.product_id,
                warehouse_id=document.warehouse_id,
                location_id=document.location_id,
                quantity_delta=-Decimal(line.quantity),
                movement_type=StockMovementType.DELIVERY,
                document_type=StockDocumentType.DELIVERY,
                document_id=document.id,
                document_reference=document.reference,
                notes=document.notes,
                occurred_at=now,
                from_warehouse_id=document.warehouse_id,
                from_location_id=document.location_id,
            )
        document.status = DocumentStatus.DONE
        document.validated_at = now
        document.validated_by_id = self.current_user.id
        await self.log_event('DELIVERY_VALIDATED', 'DELIVERIES', f'Delivery order {document.reference} validated.')
        await self.db.commit()
        return await self.get_document(document.id)

    async def cancel(self, delivery_id: UUID) -> DeliveryOrderDetailResponse:
        document = await self._get_document(delivery_id, for_update=True)
        if document.status == DocumentStatus.DONE:
            raise InventoryConflictError('Validated delivery orders cannot be canceled.')
        if document.status != DocumentStatus.CANCELED:
            document.status = DocumentStatus.CANCELED
            document.canceled_at = datetime.now(UTC)
            document.canceled_by_id = self.current_user.id
            await self.log_event('DELIVERY_CANCELED', 'DELIVERIES', f'Delivery order {document.reference} canceled.')
            await self.db.commit()
        return await self.get_document(document.id)

    async def _get_document(self, delivery_id: UUID, for_update: bool = False) -> DeliveryOrder:
        query = select(DeliveryOrder).options(selectinload(DeliveryOrder.lines)).where(DeliveryOrder.id == delivery_id)
        if for_update:
            query = query.with_for_update()
        if not self.is_unrestricted():
            query = query.where(DeliveryOrder.warehouse_id.in_(self.allowed_warehouse_ids))
        result = await self.db.execute(query)
        document = result.scalar_one_or_none()
        if document is None:
            raise InventoryNotFoundError('Delivery order not found.')
        return document

    async def _build_detail(self, document: DeliveryOrder) -> DeliveryOrderDetailResponse:
        warehouse_map, location_map, contact_map, product_map = await self.lookup_names(
            [document.warehouse_id],
            [document.location_id],
            [document.contact_id],
            [line.product_id for line in document.lines],
        )
        warehouse = warehouse_map.get(document.warehouse_id)
        location = location_map.get(document.location_id) if document.location_id else None
        contact = contact_map.get(document.contact_id) if document.contact_id else None
        return DeliveryOrderDetailResponse(
            id=document.id,
            reference=document.reference,
            status=document.status,
            scheduled_date=document.scheduled_date,
            warehouse_id=document.warehouse_id,
            warehouse_name=warehouse.name if warehouse else None,
            location_id=document.location_id,
            location_name=location.name if location else None,
            contact_id=document.contact_id,
            contact_name=contact.name if contact else None,
            responsible_user_id=document.responsible_user_id,
            notes=document.notes,
            total_lines=len(document.lines),
            total_quantity=sum((Decimal(line.quantity) for line in document.lines), Decimal('0')),
            created_at=document.created_at,
            updated_at=document.updated_at,
            delivery_address=document.delivery_address,
            validated_at=document.validated_at,
            canceled_at=document.canceled_at,
            lines=[
                DeliveryLineResponse(
                    id=line.id,
                    product_id=line.product_id,
                    sku=product_map[line.product_id].sku,
                    product_name=product_map[line.product_id].name,
                    quantity=Decimal(line.quantity),
                )
                for line in document.lines
            ],
        )
