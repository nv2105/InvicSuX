from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.schemas.products import ProductListItemResponse, ProductUpsertRequest
from app.services.inventory_base import InventoryConflictError, InventoryNotFoundError
from app.services.product_service import ProductService

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> ProductService:
    return ProductService(db, current_user)


@router.get('', response_model=list[ProductListItemResponse])
async def list_products(search: str | None = None, service: ProductService = Depends(get_service)):
    return await service.list_products(search=search)


@router.get('/{product_id}', response_model=ProductListItemResponse)
async def get_product(product_id: str, service: ProductService = Depends(get_service)):
    try:
        return await service.get_product(UUID(product_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post('', response_model=ProductListItemResponse, status_code=status.HTTP_201_CREATED)
async def create_product(payload: ProductUpsertRequest, service: ProductService = Depends(get_service)):
    try:
        return await service.create_product(payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.put('/{product_id}', response_model=ProductListItemResponse)
async def update_product(product_id: str, payload: ProductUpsertRequest, service: ProductService = Depends(get_service)):
    try:
        return await service.update_product(UUID(product_id), payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
