from fastapi import APIRouter

from app.api.v1.endpoints.adjustments import router as adjustments_router
from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.deliveries import router as deliveries_router
from app.api.v1.endpoints.products import router as products_router
from app.api.v1.endpoints.receipts import router as receipts_router
from app.api.v1.endpoints.reporting import dashboard_router, ledger_router
from app.api.v1.endpoints.transfers import router as transfers_router
from app.api.v1.endpoints.warehouses import router as warehouses_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix='/auth', tags=['auth'])
api_router.include_router(admin_router, prefix='/admin', tags=['admin'])
api_router.include_router(products_router, prefix='/products', tags=['products'])
api_router.include_router(warehouses_router, prefix='/warehouses', tags=['warehouses'])
api_router.include_router(receipts_router, prefix='/receipts', tags=['receipts'])
api_router.include_router(deliveries_router, prefix='/deliveries', tags=['deliveries'])
api_router.include_router(transfers_router, prefix='/transfers', tags=['transfers'])
api_router.include_router(adjustments_router, prefix='/adjustments', tags=['adjustments'])
api_router.include_router(ledger_router, prefix='/stock-ledger', tags=['stock-ledger'])
api_router.include_router(dashboard_router, prefix='/dashboard', tags=['dashboard'])
