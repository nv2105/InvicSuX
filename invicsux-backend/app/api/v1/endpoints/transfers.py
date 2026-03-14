from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.enums import DocumentStatus
from app.schemas.operations import InternalTransferDetailResponse, InternalTransferUpsertRequest, OperationDocumentSummary
from app.services.inventory_base import InventoryAccessError, InventoryConflictError, InventoryNotFoundError
from app.services.transfer_service import InternalTransferService

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> InternalTransferService:
    return InternalTransferService(db, current_user)


@router.get('', response_model=list[OperationDocumentSummary])
async def list_transfers(document_status: str | None = None, warehouse_id: str | None = None, search: str | None = None, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.list_documents(
            status=DocumentStatus(document_status) if document_status else None,
            warehouse_id=UUID(warehouse_id) if warehouse_id else None,
            search=search,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('', response_model=InternalTransferDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_transfer(payload: InternalTransferUpsertRequest, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.create_document(payload)
    except (InventoryConflictError, InventoryNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.get('/{transfer_id}', response_model=InternalTransferDetailResponse)
async def get_transfer(transfer_id: str, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.get_document(UUID(transfer_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.put('/{transfer_id}', response_model=InternalTransferDetailResponse)
async def update_transfer(transfer_id: str, payload: InternalTransferUpsertRequest, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.update_document(UUID(transfer_id), payload)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post('/{transfer_id}/mark-ready', response_model=InternalTransferDetailResponse)
async def mark_transfer_ready(transfer_id: str, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.mark_ready(UUID(transfer_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{transfer_id}/validate', response_model=InternalTransferDetailResponse)
async def validate_transfer(transfer_id: str, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.validate(UUID(transfer_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post('/{transfer_id}/cancel', response_model=InternalTransferDetailResponse)
async def cancel_transfer(transfer_id: str, service: InternalTransferService = Depends(get_service)):
    try:
        return await service.cancel(UUID(transfer_id))
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
