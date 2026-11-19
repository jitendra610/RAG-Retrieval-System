from fastapi import FastAPI
from sqlalchemy import text
from app.api.documents import router as document_router
from app.api.ingestion import router as ingestion_router
from app.db.session import engine

app = FastAPI(title="Scalable RAG Platform", version="0.1.0")
app.include_router(document_router, prefix="/api/v1")
app.include_router(ingestion_router, prefix="/api/v1")

@app.get("/health/live")
async def live():
    return {"status": "alive"}

@app.get("/health/ready")
async def ready():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ready", "postgres": "ok"}
    except Exception:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Database unavailable")
