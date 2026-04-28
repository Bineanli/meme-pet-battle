from fastapi import APIRouter

from app.api.v1.identify import router as identify_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(identify_router, tags=["identify"])

__all__ = ["api_v1_router"]
