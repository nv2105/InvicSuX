from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Iterable
from uuid import UUID, uuid4

from sqlalchemy import select

from app.models.inventory import StockBalance, StockLedger
from app.models.enums import StockDocumentType, StockMovementType
from app.schemas.operations import DeliveryLineInput, TransferLineInput
from app.services.inventory_base import InventoryBaseService, InventoryConflictError, StockAvailabilityResult


class StockService(InventoryBaseService):
    async def get_balance(
        self,
        *,
        product_id: UUID,
        warehouse_id: UUID,
        location_id: UUID | None,
        for_update: bool = False,
        create_if_missing: bool = False,
        reorder_threshold: Decimal | None = None,
    ) -> StockBalance | None:
        query = select(StockBalance).where(
            StockBalance.product_id == product_id,
            StockBalance.warehouse_id == warehouse_id,
        )
        if location_id is None:
            query = query.where(StockBalance.location_id.is_(None))
        else:
            query = query.where(StockBalance.location_id == location_id)
        if for_update:
            query = query.with_for_update()
        result = await self.db.execute(query)
        balance = result.scalar_one_or_none()
        if balance is None and create_if_missing:
            balance = StockBalance(
                product_id=product_id,
                warehouse_id=warehouse_id,
                location_id=location_id,
                on_hand_quantity=Decimal('0'),
                reserved_quantity=Decimal('0'),
                reorder_threshold=reorder_threshold,
            )
            self.db.add(balance)
            await self.db.flush()
        return balance

    async def get_available_quantity(self, *, product_id: UUID, warehouse_id: UUID, location_id: UUID | None) -> Decimal:
        balance = await self.get_balance(product_id=product_id, warehouse_id=warehouse_id, location_id=location_id)
        if balance is None:
            return Decimal('0')
        return Decimal(balance.on_hand_quantity or 0) - Decimal(balance.reserved_quantity or 0)

    async def check_outgoing_availability(
        self,
        *,
        lines: Iterable[DeliveryLineInput | TransferLineInput],
        warehouse_id: UUID,
        location_id: UUID | None,
    ) -> StockAvailabilityResult:
        shortages: list[dict[str, object]] = []
        product_map = await self.get_product_map([line.product_id for line in lines])
        for line in lines:
            available = await self.get_available_quantity(
                product_id=line.product_id,
                warehouse_id=warehouse_id,
                location_id=location_id,
            )
            requested = Decimal(line.quantity)
            if available < requested:
                product = product_map[line.product_id]
                shortages.append(
                    {
                        'product_id': line.product_id,
                        'product_name': product.name,
                        'sku': product.sku,
                        'available_quantity': available,
                        'requested_quantity': requested,
                    }
                )
        return StockAvailabilityResult(is_available=not shortages, shortages=shortages)

    async def apply_movement(
        self,
        *,
        product_id: UUID,
        warehouse_id: UUID,
        location_id: UUID | None,
        quantity_delta: Decimal,
        movement_type: StockMovementType,
        document_type: StockDocumentType,
        document_id: UUID | None,
        document_reference: str,
        movement_group_id: UUID | None = None,
        from_warehouse_id: UUID | None = None,
        from_location_id: UUID | None = None,
        to_warehouse_id: UUID | None = None,
        to_location_id: UUID | None = None,
        unit_cost: Decimal | None = None,
        notes: str | None = None,
        occurred_at: datetime | None = None,
    ) -> StockLedger:
        movement_group_id = movement_group_id or uuid4()
        occurred_at = occurred_at or datetime.now(UTC)
        balance = await self.get_balance(
            product_id=product_id,
            warehouse_id=warehouse_id,
            location_id=location_id,
            for_update=True,
            create_if_missing=quantity_delta >= 0,
        )
        if balance is None:
            raise InventoryConflictError('Stock balance does not exist for the selected product and location.')

        current_on_hand = Decimal(balance.on_hand_quantity or 0)
        current_reserved = Decimal(balance.reserved_quantity or 0)
        available_before = current_on_hand - current_reserved
        if quantity_delta < 0 and available_before < abs(Decimal(quantity_delta)):
            raise InventoryConflictError('Insufficient available stock for the requested movement.')

        new_on_hand = current_on_hand + Decimal(quantity_delta)
        if new_on_hand < 0:
            raise InventoryConflictError('Stock cannot become negative.')

        balance.on_hand_quantity = new_on_hand
        ledger_entry = StockLedger(
            movement_group_id=movement_group_id,
            movement_type=movement_type,
            document_type=document_type,
            document_id=document_id,
            document_reference=document_reference,
            product_id=product_id,
            warehouse_id=warehouse_id,
            location_id=location_id,
            from_warehouse_id=from_warehouse_id,
            from_location_id=from_location_id,
            to_warehouse_id=to_warehouse_id,
            to_location_id=to_location_id,
            quantity_delta=Decimal(quantity_delta),
            balance_after=new_on_hand,
            unit_cost=unit_cost,
            occurred_at=occurred_at,
            created_by_id=self.current_user.id,
            notes=notes,
        )
        self.db.add(ledger_entry)
        await self.db.flush()
        return ledger_entry
