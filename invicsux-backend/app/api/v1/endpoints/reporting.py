from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.models.enums import DocumentStatus, StockDocumentType
from app.schemas.dashboard import DashboardKpisResponse
from app.schemas.stock_ledger import StockLedgerEntryResponse
from app.services.inventory_base import InventoryAccessError
from app.services.reporting_service import DashboardService, StockLedgerService

ledger_router = APIRouter()
dashboard_router = APIRouter()


def get_ledger_service(current_user: CurrentUser, db=Depends(get_db_session)) -> StockLedgerService:
    return StockLedgerService(db, current_user)


def get_dashboard_service(current_user: CurrentUser, db=Depends(get_db_session)) -> DashboardService:
    return DashboardService(db, current_user)


@ledger_router.get('', response_model=list[StockLedgerEntryResponse])
async def list_stock_ledger(document_type: str | None = None, movement_type: str | None = None, warehouse_id: str | None = None, location_id: str | None = None, product_id: str | None = None, search: str | None = None, date_from: str | None = None, date_to: str | None = None, service: StockLedgerService = Depends(get_ledger_service)):
    from datetime import datetime
    from app.models.enums import StockMovementType
    try:
        return await service.list_entries(
            document_type=StockDocumentType(document_type) if document_type else None,
            movement_type=StockMovementType(movement_type) if movement_type else None,
            warehouse_id=UUID(warehouse_id) if warehouse_id else None,
            location_id=UUID(location_id) if location_id else None,
            product_id=UUID(product_id) if product_id else None,
            search=search,
            date_from=datetime.fromisoformat(date_from) if date_from else None,
            date_to=datetime.fromisoformat(date_to) if date_to else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@dashboard_router.get('/kpis', response_model=DashboardKpisResponse)
async def get_dashboard_kpis(document_types: list[str] | None = None, document_status: str | None = None, warehouse_id: str | None = None, location_id: str | None = None, category_id: str | None = None, service: DashboardService = Depends(get_dashboard_service)):
    try:
        parsed_document_types = [StockDocumentType(item) for item in document_types] if document_types else None
        return await service.get_kpis(
            document_types=parsed_document_types,
            status=DocumentStatus(document_status) if document_status else None,
            warehouse_id=UUID(warehouse_id) if warehouse_id else None,
            location_id=UUID(location_id) if location_id else None,
            category_id=UUID(category_id) if category_id else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
