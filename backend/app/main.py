"""
APEX: Advanced Promotion Evaluation and eXplainable Pricing Optimization Engine
Main application entry point.
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import logging

from app.core.config import settings
from app.core.database import engine, Base
from app.api import health, root

# Configure logging
logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Note: Database tables are managed by Alembic migrations, not created directly here.
# To initialize the database: alembic upgrade head

# Create FastAPI app
app = FastAPI(
    title="APEX",
    description="Advanced Promotion Evaluation and eXplainable Pricing Optimization Engine",
    version="0.1.0",
)

# Include routers
app.include_router(root.router)
app.include_router(health.router)


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
