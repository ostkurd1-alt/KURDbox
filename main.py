"""
KURDOST Unified API Key Orchestrator
FastAPI backend — SQLite storage, smart routing, failover, rate-limit tracking
"""

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import logging

from state import orchestrator
from router import router as api_router
from database import init_db
import database_models

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("kurdost")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 KURDOST Orchestrator starting...")
    # Initialize database
    init_db()
    # Start background health-check loop
    task = asyncio.create_task(orchestrator.health_check_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    logger.info("🛑 KURDOST Orchestrator stopped.")


app = FastAPI(
    title="KURDOST Unified API Key Orchestrator",
    description="Smart middleware layer for managing and distributing LLM API keys across multiple providers.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["root"])
async def root():
    return {
        "name": "KURDOST Unified API Key Orchestrator",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
