from fastapi import APIRouter

from routes.v1 import v1_master_router

api_router = APIRouter(prefix="/api")

api_router.include_router(v1_master_router, prefix="/v1", tags=["v1"])