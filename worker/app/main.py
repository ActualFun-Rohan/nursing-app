from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
import structlog
import os

from app.config import settings
from app.db import get_supabase_admin
from app.poller import start_poller, stop_poller

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("worker_starting", version="0.1.0")
    await start_poller()
    yield
    # Shutdown
    logger.info("worker_shutting_down")
    await stop_poller()

app = FastAPI(
    title="NurseDeck Worker",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS - restrict to web origin in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.WEB_ORIGIN] if settings.WEB_ORIGIN else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Liveness probe and wake-up endpoint."""
    return HealthResponse()

@app.get("/ready")
async def readiness_check():
    """Readiness probe - checks DB connectivity."""
    try:
        supabase = get_supabase_admin()
        # Simple query to verify connection
        supabase.table("documents").select("id").limit(1).execute()
        return {"status": "ready"}
    except Exception as e:
        logger.error("readiness_check_failed", error=str(e), error_repr=repr(e))
        raise HTTPException(status_code=503, detail=f"Service not ready: {e}")

# Import and include routers
from app.routes import ask, jobs, documents

app.include_router(ask.router, prefix="/api", tags=["ask"])
app.include_router(jobs.router, prefix="/api", tags=["jobs"])
app.include_router(documents.router, prefix="/api", tags=["documents"])