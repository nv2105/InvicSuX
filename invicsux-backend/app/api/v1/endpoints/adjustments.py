from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.enums import DocumentStatus
from app.schemas.operations import InventoryAdjustmentDetailResponse, InventoryAdjustmentUpsertRequest, OperationDocumentSummary
from app.services.adjustment_service import InventoryAdjustmentService
from app.services.inventory_base import InventoryAccessError, InventoryConflictError, InventoryNotFoundError

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> InventoryAdjustmentService:
    return InventoryAdjustmentService(db, current_user)


@router.get('', response_model=list[OperationDocumentSummary])
async def list_adjustments(document_status: str | None = None, warehouse_id: str | None = None, location_id: str | None = None, search: str | None = None, service: InventoryAdjustmentService = Depends(get_service)):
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


@router.post('', response_model=InventoryAdjustmentDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_adjustment(payload: InventoryAdjustmentUpsertRequest, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.create_document(payload)
    except (InventoryConflictError, InventoryNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.get('/{adjustment_id}', response_model=InventoryAdjustmentDetailResponse)
async def get_adjustment(adjustment_id: str, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.get_document(UUID(adjustment_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.put('/{adjustment_id}', response_model=InventoryAdjustmentDetailResponse)
async def update_adjustment(adjustment_id: str, payload: InventoryAdjustmentUpsertRequest, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.update_document(UUID(adjustment_id), payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('/{adjustment_id}/mark-ready', response_model=InventoryAdjustmentDetailResponse)
async def mark_adjustment_ready(adjustment_id: str, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.mark_ready(UUID(adjustment_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{adjustment_id}/validate', response_model=InventoryAdjustmentDetailResponse)
async def validate_adjustment(adjustment_id: str, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.validate(UUID(adjustment_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{adjustment_id}/cancel', response_model=InventoryAdjustmentDetailResponse)
async def cancel_adjustment(adjustment_id: str, service: InventoryAdjustmentService = Depends(get_service)):
    try:
        return await service.cancel(UUID(adjustment_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
