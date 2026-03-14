from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.enums import DocumentStatus
from app.schemas.operations import DeliveryOrderDetailResponse, DeliveryOrderUpsertRequest, OperationDocumentSummary
from app.services.delivery_service import DeliveryOrderService
from app.services.inventory_base import InventoryAccessError, InventoryConflictError, InventoryNotFoundError

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> DeliveryOrderService:
    return DeliveryOrderService(db, current_user)


@router.get('', response_model=list[OperationDocumentSummary])
async def list_deliveries(document_status: str | None = None, warehouse_id: str | None = None, location_id: str | None = None, search: str | None = None, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.list_documents(
            status=DocumentStatus(document_status) if document_status else None,
            warehouse_id=UUID(warehouse_id) if warehouse_id else None,
            location_id=UUID(location_id) if location_id else None,
            search=search,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('', response_model=DeliveryOrderDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_delivery(payload: DeliveryOrderUpsertRequest, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.create_document(payload)
    except (InventoryConflictError, InventoryNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.get('/{delivery_id}', response_model=DeliveryOrderDetailResponse)
async def get_delivery(delivery_id: str, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.get_document(UUID(delivery_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.put('/{delivery_id}', response_model=DeliveryOrderDetailResponse)
async def update_delivery(delivery_id: str, payload: DeliveryOrderUpsertRequest, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.update_document(UUID(delivery_id), payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('/{delivery_id}/mark-ready', response_model=DeliveryOrderDetailResponse)
async def mark_delivery_ready(delivery_id: str, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.mark_ready(UUID(delivery_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{delivery_id}/validate', response_model=DeliveryOrderDetailResponse)
async def validate_delivery(delivery_id: str, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.validate(UUID(delivery_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{delivery_id}/cancel', response_model=DeliveryOrderDetailResponse)
async def cancel_delivery(delivery_id: str, service: DeliveryOrderService = Depends(get_service)):
    try:
        return await service.cancel(UUID(delivery_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
