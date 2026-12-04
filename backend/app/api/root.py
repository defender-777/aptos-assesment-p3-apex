"""Root endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/", tags=["root"])
async def root():
    """Root endpoint - API information."""
    return {
        "name": "APEX",
        "description": "Advanced Promotion Evaluation and eXplainable Pricing Optimization Engine",
        "version": "0.1.0",
        "status": "under development",
    }
