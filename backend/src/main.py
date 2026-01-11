"""FastAPI application entry point for HotSeatAI."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .ai import model_manager
from .api import router as api_router
from .api import ws_router
from .api.middleware.error_handler import error_handler_middleware
from .storage.database import database

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("HOTSEAT_LOG_LEVEL", "INFO").upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    logger.info("Starting HotSeatAI...")

    # Initialize database
    await database.connect()
    logger.info("Database connected")

    yield

    # Shutdown
    logger.info("Shutting down HotSeatAI...")

    # Cancel any active model downloads
    cancelled_count = model_manager.cancel_all()
    if cancelled_count > 0:
        logger.info(f"Cancelled {cancelled_count} active download(s)")
        # Brief delay to allow cancellation to propagate
        await asyncio.sleep(0.2)

    # Close database
    await database.disconnect()
    logger.info("Database disconnected")
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="HotSeatAI",
    description="AI-powered interview practice simulator with real-time feedback",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "tauri://localhost",  # Tauri app origin
        "https://tauri.localhost",  # Tauri v2 origin
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add error handling middleware
app.middleware("http")(error_handler_middleware)

# Include API routes
app.include_router(api_router, prefix="/api/v1")

# Include WebSocket routes
app.include_router(ws_router, prefix="/api/v1")

# Serve static files (frontend build) in production
static_dir = Path(__file__).parent.parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "0.9.0",
        "database": database.is_connected,
    }


def run():
    """Run the application with uvicorn."""
    import uvicorn

    host = os.getenv("HOTSEAT_HOST", "127.0.0.1")
    port = int(os.getenv("HOTSEAT_PORT", "8000"))

    uvicorn.run(
        "src.main:app",
        host=host,
        port=port,
        reload=os.getenv("HOTSEAT_DEV_MODE", "false").lower() == "true",
    )


if __name__ == "__main__":
    run()
