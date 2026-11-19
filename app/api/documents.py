from uuid import uuid4
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.db.session import get_db
from app.db.models.documents import Document

router = APIRouter(prefix="/documents", tags=["documents"])

class RegisterDocument(BaseModel):
    external_id: str = Field(min_length=1, max_length=255)
    filename: str = Field(min_length=1, max_length=512)

class DocumentResponse(BaseModel):
    id: str
    external_id: str
    filename: str
    status: str

# Lesson 1 demo only. Replace this with JWT-derived tenant identity before deployment.
def demo_tenant(x_tenant_id: str = Header(...)) -> str:
    if not x_tenant_id.strip():
        raise HTTPException(400, "Invalid tenant header")
    return x_tenant_id

@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def register_document(payload: RegisterDocument,
                            tenant_id: str = Depends(demo_tenant),
                            db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(Document).where(
        Document.tenant_id == tenant_id, Document.external_id == payload.external_id
    ))
    if existing:
        return DocumentResponse(id=existing.id, external_id=existing.external_id,
                                filename=existing.filename, status=existing.status)
    doc = Document(tenant_id=tenant_id, external_id=payload.external_id,
                   filename=payload.filename)
    db.add(doc)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        doc = await db.scalar(select(Document).where(
            Document.tenant_id == tenant_id, Document.external_id == payload.external_id
        ))
        if doc is None:
            raise
    await db.refresh(doc)
    return DocumentResponse(id=doc.id, external_id=doc.external_id,
                            filename=doc.filename, status=doc.status)

@router.get("", response_model=list[DocumentResponse])
async def list_documents(tenant_id: str = Depends(demo_tenant),
                         db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(Document).where(Document.tenant_id == tenant_id)
                            .order_by(Document.created_at.desc()).limit(100))).all()
    return [DocumentResponse(id=d.id, external_id=d.external_id,
                             filename=d.filename, status=d.status) for d in rows]
