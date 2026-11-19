from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.documents import demo_tenant
from app.db.session import get_db
from app.ingestion.service import ingest

router = APIRouter(prefix="/ingestion", tags=["ingestion"])

@router.post("/upload")
async def upload_document(
    external_id: str = Form(...),
    file: UploadFile = File(...),
    tenant_id: str = Depends(demo_tenant),
    db: AsyncSession = Depends(get_db),
):
    return await ingest(db, tenant_id, external_id, file)
