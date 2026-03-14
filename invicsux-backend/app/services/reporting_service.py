from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, or_, select

from app.models.inventory import (
    DeliveryLine,
    DeliveryOrder,
    InternalTransfer,
    InternalTransferLine,
    InventoryAdjustment,
    InventoryAdjustmentLine,
    Product,
    Receipt,
    ReceiptLine,
    StockBalance,
    StockLedger,
)
from app.models.enums import DocumentStatus, StockDocumentType
from app.schemas.dashboard import DashboardKpisResponse, DashboardRecentMove, DashboardStatusCount
from app.schemas.stock_ledger import StockLedgerEntryResponse
from app.services.inventory_base import InventoryBaseService


class StockLedgerService(InventoryBaseService):
    async def list_entries(self, *, document_type=None, movement_type=None, warehouse_id=None, location_id=None, product_id=None, search=None, date_from=None, date_to=None):
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        query = select(StockLedger).order_by(StockLedger.occurred_at.desc(), StockLedger.created_at.desc())
        if not self.is_unrestricted():
            query = query.where(StockLedger.warehouse_id.in_(self.allowed_warehouse_ids))
        if document_type:
            query = query.where(StockLedger.document_type == document_type)
        if movement_type:
            query = query.where(StockLedger.movement_type == movement_type)
        if warehouse_id:
            query = query.where(StockLedger.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(StockLedger.location_id == location_id)
        if product_id:
            query = query.where(StockLedger.product_id == product_id)
        if search:
            query = query.where(StockLedger.document_reference.ilike(f'%{search}%'))
        if date_from:
            query = query.where(StockLedger.occurred_at >= date_from)
        if date_to:
            query = query.where(StockLedger.occurred_at <= date_to)
        entries = (await self.db.execute(query)).scalars().all()
        warehouse_map, location_map, _, product_map = await self.lookup_names(
            [entry.warehouse_id for entry in entries] + [entry.from_warehouse_id for entry in entries] + [entry.to_warehouse_id for entry in entries],
            [entry.location_id for entry in entries] + [entry.from_location_id for entry in entries] + [entry.to_location_id for entry in entries],
            [],
            [entry.product_id for entry in entries],
        )
        return [
            StockLedgerEntryResponse(
                id=entry.id,
                movement_group_id=entry.movement_group_id,
                movement_type=entry.movement_type,
                document_type=entry.document_type,
                document_id=entry.document_id,
                document_reference=entry.document_reference,
                product_id=entry.product_id,
                product_name=product_map[entry.product_id].name if entry.product_id in product_map else None,
                sku=product_map[entry.product_id].sku if entry.product_id in product_map else None,
                warehouse_id=entry.warehouse_id,
                warehouse_name=warehouse_map[entry.warehouse_id].name if entry.warehouse_id in warehouse_map else None,
                location_id=entry.location_id,
                location_name=location_map[entry.location_id].name if entry.location_id and entry.location_id in location_map else None,
                from_warehouse_id=entry.from_warehouse_id,
                from_warehouse_name=warehouse_map[entry.from_warehouse_id].name if entry.from_warehouse_id and entry.from_warehouse_id in warehouse_map else None,
                from_location_id=entry.from_location_id,
                from_location_name=location_map[entry.from_location_id].name if entry.from_location_id and entry.from_location_id in location_map else None,
                to_warehouse_id=entry.to_warehouse_id,
                to_warehouse_name=warehouse_map[entry.to_warehouse_id].name if entry.to_warehouse_id and entry.to_warehouse_id in warehouse_map else None,
                to_location_id=entry.to_location_id,
                to_location_name=location_map[entry.to_location_id].name if entry.to_location_id and entry.to_location_id in location_map else None,
                quantity_delta=Decimal(entry.quantity_delta),
                balance_after=Decimal(entry.balance_after),
                unit_cost=Decimal(entry.unit_cost) if entry.unit_cost is not None else None,
                occurred_at=entry.occurred_at,
                created_at=entry.created_at,
                notes=entry.notes,
            )
            for entry in entries
        ]


class DashboardService(InventoryBaseService):
    async def get_kpis(self, *, document_types=None, status=None, warehouse_id=None, location_id=None, category_id=None):
        if warehouse_id:
            self.assert_warehouse_access(warehouse_id)
        selected_types = set(document_types or [StockDocumentType.RECEIPT, StockDocumentType.DELIVERY, StockDocumentType.TRANSFER, StockDocumentType.ADJUSTMENT])

        stock_query = select(StockBalance.product_id, StockBalance.on_hand_quantity, StockBalance.reorder_threshold, Product.reorder_threshold.label('product_reorder_threshold')).join(Product, Product.id == StockBalance.product_id)
        if not self.is_unrestricted():
            stock_query = stock_query.where(StockBalance.warehouse_id.in_(self.allowed_warehouse_ids))
        if warehouse_id:
            stock_query = stock_query.where(StockBalance.warehouse_id == warehouse_id)
        if location_id:
            stock_query = stock_query.where(StockBalance.location_id == location_id)
        if category_id:
            stock_query = stock_query.where(Product.category_id == category_id)
        stock_rows = (await self.db.execute(stock_query)).all()

        total_products_in_stock = len({row.product_id for row in stock_rows if Decimal(row.on_hand_quantity or 0) > 0})
        total_on_hand_quantity = sum((Decimal(row.on_hand_quantity or 0) for row in stock_rows), Decimal('0'))
        by_product: dict[UUID, dict[str, Decimal]] = {}
        for row in stock_rows:
            entry = by_product.setdefault(row.product_id, {'on_hand': Decimal('0'), 'threshold': Decimal(row.reorder_threshold or row.product_reorder_threshold or 0)})
            entry['on_hand'] += Decimal(row.on_hand_quantity or 0)
        low_stock_items = sum(1 for item in by_product.values() if item['on_hand'] > 0 and item['threshold'] > 0 and item['on_hand'] <= item['threshold'])

        products_query = select(Product.id)
        if category_id:
            products_query = products_query.where(Product.category_id == category_id)
        product_ids = set((await self.db.execute(products_query)).scalars().all())
        out_of_stock_items = sum(1 for product_id in product_ids if by_product.get(product_id, {'on_hand': Decimal('0')})['on_hand'] <= 0)

        pending_receipts = await self._count_receipts(selected_types, status, warehouse_id, location_id, category_id)
        pending_deliveries = await self._count_deliveries(selected_types, status, warehouse_id, location_id, category_id)
        internal_transfers_scheduled = await self._count_transfers(selected_types, status, warehouse_id, category_id)
        status_counts = await self._status_counts(selected_types, status, warehouse_id, location_id, category_id)
        recent_moves = await self._recent_moves(selected_types, warehouse_id, location_id, category_id)

        return DashboardKpisResponse(
            total_products_in_stock=total_products_in_stock,
            total_on_hand_quantity=total_on_hand_quantity,
            low_stock_items=low_stock_items,
            out_of_stock_items=out_of_stock_items,
            pending_receipts=pending_receipts,
            pending_deliveries=pending_deliveries,
            internal_transfers_scheduled=internal_transfers_scheduled,
            recent_moves=recent_moves,
            status_counts=status_counts,
        )

    async def _count_receipts(self, selected_types, status, warehouse_id, location_id, category_id) -> int:
        if StockDocumentType.RECEIPT not in selected_types:
            return 0
        query = select(func.count(func.distinct(Receipt.id))).select_from(Receipt)
        if category_id:
            query = query.join(ReceiptLine, ReceiptLine.receipt_id == Receipt.id).join(Product, Product.id == ReceiptLine.product_id).where(Product.category_id == category_id)
        if not self.is_unrestricted():
            query = query.where(Receipt.warehouse_id.in_(self.allowed_warehouse_ids))
        if warehouse_id:
            query = query.where(Receipt.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(Receipt.location_id == location_id)
        query = query.where(Receipt.status == status) if status else query.where(Receipt.status.in_([DocumentStatus.DRAFT, DocumentStatus.WAITING, DocumentStatus.READY]))
        return int((await self.db.execute(query)).scalar_one() or 0)

    async def _count_deliveries(self, selected_types, status, warehouse_id, location_id, category_id) -> int:
        if StockDocumentType.DELIVERY not in selected_types:
            return 0
        query = select(func.count(func.distinct(DeliveryOrder.id))).select_from(DeliveryOrder)
        if category_id:
            query = query.join(DeliveryLine, DeliveryLine.delivery_order_id == DeliveryOrder.id).join(Product, Product.id == DeliveryLine.product_id).where(Product.category_id == category_id)
        if not self.is_unrestricted():
            query = query.where(DeliveryOrder.warehouse_id.in_(self.allowed_warehouse_ids))
        if warehouse_id:
            query = query.where(DeliveryOrder.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(DeliveryOrder.location_id == location_id)
        query = query.where(DeliveryOrder.status == status) if status else query.where(DeliveryOrder.status.in_([DocumentStatus.DRAFT, DocumentStatus.WAITING, DocumentStatus.READY]))
        return int((await self.db.execute(query)).scalar_one() or 0)

    async def _count_transfers(self, selected_types, status, warehouse_id, category_id) -> int:
        if StockDocumentType.TRANSFER not in selected_types:
            return 0
        query = select(func.count(func.distinct(InternalTransfer.id))).select_from(InternalTransfer)
        if category_id:
            query = query.join(InternalTransferLine, InternalTransferLine.transfer_id == InternalTransfer.id).join(Product, Product.id == InternalTransferLine.product_id).where(Product.category_id == category_id)
        if not self.is_unrestricted():
            query = query.where(or_(InternalTransfer.source_warehouse_id.in_(self.allowed_warehouse_ids), InternalTransfer.destination_warehouse_id.in_(self.allowed_warehouse_ids)))
        if warehouse_id:
            query = query.where(or_(InternalTransfer.source_warehouse_id == warehouse_id, InternalTransfer.destination_warehouse_id == warehouse_id))
        query = query.where(InternalTransfer.status == status) if status else query.where(InternalTransfer.status.in_([DocumentStatus.DRAFT, DocumentStatus.WAITING, DocumentStatus.READY]))
        return int((await self.db.execute(query)).scalar_one() or 0)

    async def _status_counts(self, selected_types, status_filter, warehouse_id, location_id, category_id):
        counts: list[DashboardStatusCount] = []
        counts.extend(await self._single_status_counts(selected_types, StockDocumentType.RECEIPT, Receipt, ReceiptLine, ReceiptLine.receipt_id, Receipt.status, Receipt.warehouse_id, Receipt.location_id, warehouse_id, location_id, category_id, status_filter))
        counts.extend(await self._single_status_counts(selected_types, StockDocumentType.DELIVERY, DeliveryOrder, DeliveryLine, DeliveryLine.delivery_order_id, DeliveryOrder.status, DeliveryOrder.warehouse_id, DeliveryOrder.location_id, warehouse_id, location_id, category_id, status_filter))
        counts.extend(await self._single_status_counts(selected_types, StockDocumentType.ADJUSTMENT, InventoryAdjustment, InventoryAdjustmentLine, InventoryAdjustmentLine.adjustment_id, InventoryAdjustment.status, InventoryAdjustment.warehouse_id, InventoryAdjustment.location_id, warehouse_id, location_id, category_id, status_filter))
        if StockDocumentType.TRANSFER in selected_types:
            query = select(InternalTransfer.status, func.count(func.distinct(InternalTransfer.id))).select_from(InternalTransfer)
            if category_id:
                query = query.join(InternalTransferLine, InternalTransferLine.transfer_id == InternalTransfer.id).join(Product, Product.id == InternalTransferLine.product_id).where(Product.category_id == category_id)
            if not self.is_unrestricted():
                query = query.where(or_(InternalTransfer.source_warehouse_id.in_(self.allowed_warehouse_ids), InternalTransfer.destination_warehouse_id.in_(self.allowed_warehouse_ids)))
            if warehouse_id:
                query = query.where(or_(InternalTransfer.source_warehouse_id == warehouse_id, InternalTransfer.destination_warehouse_id == warehouse_id))
            if status_filter:
                query = query.where(InternalTransfer.status == status_filter)
            query = query.group_by(InternalTransfer.status)
            rows = (await self.db.execute(query)).all()
            counts.extend([DashboardStatusCount(document_type=StockDocumentType.TRANSFER, status=row[0], total=row[1]) for row in rows])
        return counts

    async def _single_status_counts(self, selected_types, doc_type, model, line_model, line_fk, status_column, warehouse_column, location_column, warehouse_id, location_id, category_id, status_filter):
        if doc_type not in selected_types:
            return []
        query = select(status_column, func.count(func.distinct(model.id))).select_from(model)
        if category_id:
            query = query.join(line_model, line_fk == model.id).join(Product, Product.id == line_model.product_id).where(Product.category_id == category_id)
        if not self.is_unrestricted():
            query = query.where(warehouse_column.in_(self.allowed_warehouse_ids))
        if warehouse_id:
            query = query.where(warehouse_column == warehouse_id)
        if location_id:
            query = query.where(location_column == location_id)
        if status_filter:
            query = query.where(status_column == status_filter)
        query = query.group_by(status_column)
        rows = (await self.db.execute(query)).all()
        return [DashboardStatusCount(document_type=doc_type, status=row[0], total=row[1]) for row in rows]

    async def _recent_moves(self, selected_types, warehouse_id, location_id, category_id):
        query = select(StockLedger).order_by(StockLedger.occurred_at.desc()).limit(10)
        if selected_types:
            query = query.where(StockLedger.document_type.in_(selected_types))
        if not self.is_unrestricted():
            query = query.where(StockLedger.warehouse_id.in_(self.allowed_warehouse_ids))
        if warehouse_id:
            query = query.where(StockLedger.warehouse_id == warehouse_id)
        if location_id:
            query = query.where(StockLedger.location_id == location_id)
        if category_id:
            query = query.join(Product, Product.id == StockLedger.product_id).where(Product.category_id == category_id)
        rows = (await self.db.execute(query)).scalars().all()
        warehouse_map, location_map, _, product_map = await self.lookup_names(
            [row.warehouse_id for row in rows],
            [row.location_id for row in rows],
            [],
            [row.product_id for row in rows],
        )
        return [
            DashboardRecentMove(
                ledger_id=row.id,
                occurred_at=row.occurred_at,
                movement_type=row.movement_type,
                document_type=row.document_type,
                document_reference=row.document_reference,
                product_id=row.product_id,
                product_name=product_map[row.product_id].name,
                sku=product_map[row.product_id].sku,
                warehouse_id=row.warehouse_id,
                warehouse_name=warehouse_map[row.warehouse_id].name,
                location_id=row.location_id,
                location_name=location_map[row.location_id].name if row.location_id and row.location_id in location_map else None,
                quantity_delta=Decimal(row.quantity_delta),
            )
            for row in rows
        ]
