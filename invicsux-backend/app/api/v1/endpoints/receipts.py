from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.enums import DocumentStatus
from app.schemas.operations import OperationDocumentSummary, ReceiptDetailResponse, ReceiptUpsertRequest
from app.services.inventory_base import InventoryAccessError, InventoryConflictError, InventoryNotFoundError
from app.services.receipt_service import ReceiptService

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> ReceiptService:
    return ReceiptService(db, current_user)


@router.get('', response_model=list[OperationDocumentSummary])
async def list_receipts(document_status: str | None = None, warehouse_id: str | None = None, location_id: str | None = None, search: str | None = None, service: ReceiptService = Depends(get_service)):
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


@router.post('', response_model=ReceiptDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_receipt(payload: ReceiptUpsertRequest, service: ReceiptService = Depends(get_service)):
    try:
        return await service.create_document(payload)
    except (InventoryConflictError, InventoryNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.get('/{receipt_id}', response_model=ReceiptDetailResponse)
async def get_receipt(receipt_id: str, service: ReceiptService = Depends(get_service)):
    try:
        return await service.get_document(UUID(receipt_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.put('/{receipt_id}', response_model=ReceiptDetailResponse)
async def update_receipt(receipt_id: str, payload: ReceiptUpsertRequest, service: ReceiptService = Depends(get_service)):
    try:
        return await service.update_document(UUID(receipt_id), payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('/{receipt_id}/mark-ready', response_model=ReceiptDetailResponse)
async def mark_receipt_ready(receipt_id: str, service: ReceiptService = Depends(get_service)):
    try:
        return await service.mark_ready(UUID(receipt_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{receipt_id}/validate', response_model=ReceiptDetailResponse)
async def validate_receipt(receipt_id: str, service: ReceiptService = Depends(get_service)):
    try:
        return await service.validate(UUID(receipt_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{receipt_id}/cancel', response_model=ReceiptDetailResponse)
async def cancel_receipt(receipt_id: str, service: ReceiptService = Depends(get_service)):
    try:
        return await service.cancel(UUID(receipt_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
