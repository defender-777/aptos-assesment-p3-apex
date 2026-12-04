"""Health check endpoint."""
from fastapi import APIRouter, HTTPException
import logging

from app.core.database import test_database_connection

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint - verifies database connectivity."""
    db_ok = test_database_connection()
    
    if not db_ok:
        logger.error("Health check failed: database unavailable")
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
    
    return {
        "status": "healthy",
        "database": "connected",
    }
