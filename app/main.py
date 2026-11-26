import asyncio
import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.documents import router as document_router
from app.api.ingestion import router as ingestion_router
from app.db.session import engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Scalable RAG Platform")

    yield

    await engine.dispose()
    logger.info("Database connection pool closed")


app = FastAPI(
    title="Scalable RAG Platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(document_router, prefix="/api/v1")
app.include_router(ingestion_router, prefix="/api/v1")


@app.get("/health/live")
async def live():
    return {"status": "alive"}


@app.get("/health/ready")
async def ready():
    try:
        async with asyncio.timeout(3):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "postgres": "ok"
        }

    except (SQLAlchemyError, TimeoutError, OSError):
        logger.warning(
            "PostgreSQL readiness check failed",
            exc_info=True
        )

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )