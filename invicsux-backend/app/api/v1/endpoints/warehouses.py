from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.database import get_db_session
from app.core.dependencies import CurrentUser
from app.schemas.warehouses import WarehouseOptionResponse
from app.services.warehouse_service import WarehouseService

router = APIRouter()


def get_service(current_user: CurrentUser, db=Depends(get_db_session)) -> WarehouseService:
    return WarehouseService(db, current_user)


@router.get('', response_model=list[WarehouseOptionResponse])
async def list_warehouses(service: WarehouseService = Depends(get_service)):
    return await service.list_warehouses()
