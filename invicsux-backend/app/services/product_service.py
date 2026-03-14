from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.auth import User
from app.models.inventory import Product, ProductCategory, StockBalance
from app.schemas.products import ProductListItemResponse, ProductStockSnapshot, ProductUpsertRequest
from app.services.inventory_base import InventoryConflictError, InventoryNotFoundError


class ProductService:
    def __init__(self, db: AsyncSession, current_user: User) -> None:
        self.db = db
        self.current_user = current_user

    @property
    def warehouse_scope(self) -> set[UUID]:
        if self.current_user.is_superuser:
            return set()
        return {assignment.warehouse_id for assignment in self.current_user.warehouse_assignments}

    async def list_products(self, search: str | None = None) -> list[ProductListItemResponse]:
        query = (
            select(Product)
            .options(joinedload(Product.category), joinedload(Product.stock_balances).joinedload(StockBalance.warehouse), joinedload(Product.stock_balances).joinedload(StockBalance.location))
            .order_by(Product.name.asc())
        )
        if search:
            pattern = f'%{search.strip()}%'
            query = query.where(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern), Product.barcode.ilike(pattern)))

        products = list((await self.db.execute(query)).scalars().unique().all())
        return [self._serialize_product(product) for product in products]

    async def get_product(self, product_id: UUID) -> ProductListItemResponse:
        product = await self.db.get(
            Product,
            product_id,
            options=[
                joinedload(Product.category),
                joinedload(Product.stock_balances).joinedload(StockBalance.warehouse),
                joinedload(Product.stock_balances).joinedload(StockBalance.location),
            ],
        )
        if product is None:
            raise InventoryNotFoundError('Product not found.')
        return self._serialize_product(product)

    async def create_product(self, payload: ProductUpsertRequest) -> ProductListItemResponse:
        await self._ensure_unique_fields(payload)
        product = Product(
            name=payload.name.strip(),
            sku=payload.sku.strip().upper(),
            barcode=payload.barcode.strip() if payload.barcode else None,
            category_id=payload.category_id,
            unit_of_measure=payload.unit_of_measure.strip(),
            description=payload.description.strip() if payload.description else None,
            initial_stock=payload.initial_stock,
            reorder_threshold=payload.reorder_threshold,
            standard_cost=payload.standard_cost,
            is_active=payload.is_active,
        )
        self.db.add(product)
        await self.db.commit()
        return await self.get_product(product.id)

    async def update_product(self, product_id: UUID, payload: ProductUpsertRequest) -> ProductListItemResponse:
        product = await self.db.get(Product, product_id)
        if product is None:
            raise InventoryNotFoundError('Product not found.')
        await self._ensure_unique_fields(payload, product_id)
        product.name = payload.name.strip()
        product.sku = payload.sku.strip().upper()
        product.barcode = payload.barcode.strip() if payload.barcode else None
        product.category_id = payload.category_id
        product.unit_of_measure = payload.unit_of_measure.strip()
        product.description = payload.description.strip() if payload.description else None
        product.initial_stock = payload.initial_stock
        product.reorder_threshold = payload.reorder_threshold
        product.standard_cost = payload.standard_cost
        product.is_active = payload.is_active
        await self.db.commit()
        return await self.get_product(product_id)

    async def _ensure_unique_fields(self, payload: ProductUpsertRequest, product_id: UUID | None = None) -> None:
        sku_query = select(Product.id).where(func.upper(Product.sku) == payload.sku.strip().upper())
        barcode_query = select(Product.id).where(Product.barcode == payload.barcode.strip()) if payload.barcode else None
        if product_id:
            sku_query = sku_query.where(Product.id != product_id)
            if barcode_query is not None:
                barcode_query = barcode_query.where(Product.id != product_id)

        if (await self.db.execute(sku_query)).scalar_one_or_none():
            raise InventoryConflictError('A product with this SKU already exists.')
        if barcode_query is not None and (await self.db.execute(barcode_query)).scalar_one_or_none():
            raise InventoryConflictError('A product with this barcode already exists.')
        if payload.category_id:
            category = await self.db.get(ProductCategory, payload.category_id)
            if category is None:
                raise InventoryNotFoundError('Selected category does not exist.')

    def _serialize_product(self, product: Product) -> ProductListItemResponse:
        visible_balances = []
        warehouse_scope = self.warehouse_scope
        for balance in product.stock_balances:
            if warehouse_scope and balance.warehouse_id not in warehouse_scope:
                continue
            visible_balances.append(
                ProductStockSnapshot(
                    warehouse_id=balance.warehouse_id,
                    warehouse_name=balance.warehouse.name,
                    location_id=balance.location_id,
                    location_name=balance.location.name if balance.location else None,
                    on_hand_quantity=balance.on_hand_quantity,
                    reserved_quantity=balance.reserved_quantity,
                    available_quantity=balance.available_quantity,
                )
            )
        total_on_hand = sum((item.on_hand_quantity for item in visible_balances), Decimal('0'))
        total_available = sum((item.available_quantity for item in visible_balances), Decimal('0'))
        return ProductListItemResponse(
            id=product.id,
            name=product.name,
            sku=product.sku,
            barcode=product.barcode,
            category_id=product.category_id,
            category_name=product.category.name if product.category else None,
            unit_of_measure=product.unit_of_measure,
            initial_stock=product.initial_stock,
            reorder_threshold=product.reorder_threshold,
            standard_cost=product.standard_cost,
            is_active=product.is_active,
            total_on_hand_quantity=total_on_hand,
            total_available_quantity=total_available,
            stock_by_location=visible_balances,
        )
