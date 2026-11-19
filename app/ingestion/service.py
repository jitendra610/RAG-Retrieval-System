"""Lesson 2 upload lifecycle. Synchronous extraction; workers added in Lesson 3."""
import asyncio
import hashlib
import re
from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.documents import Document, DocumentVersion, IngestionJob
from app.ingestion.extract import SUPPORTED, ExtractionError, extract
from app.ingestion.storage import upload_bytes, delete_object

MAX_FILE_BYTES = 20 * 1024 * 1024  # lesson 2 bounded upload; configure for production

async def ingest(db: AsyncSession, tenant_id: str, external_id: str, file: UploadFile) -> dict:
    if not external_id or len(external_id) > 255:
        raise HTTPException(422, "Invalid external_id")
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(415, "Unsupported file format")
    # Bounded read; never load arbitrary-size uploads into memory.
    data = await file.read(MAX_FILE_BYTES + 1)
    if not data:
        raise HTTPException(422, "Empty file")
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "File exceeds 20 MiB limit")
    digest = hashlib.sha256(data).hexdigest()
    try:
        blocks = await asyncio.to_thread(extract, filename, data)
    except ExtractionError as exc:
        raise HTTPException(422, str(exc)) from exc

    # Transaction-level lock serializes concurrent uploads for this logical document.
    # All writers must follow the same advisory-lock convention.
    lock_name = f"{tenant_id}:{external_id}"
    from sqlalchemy import text
    async with db.begin():
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": lock_name})
        doc = await db.scalar(select(Document).where(
            Document.tenant_id == tenant_id, Document.external_id == external_id))
        if doc is None:
            doc = Document(tenant_id=tenant_id, external_id=external_id, filename=filename)
            db.add(doc)
            await db.flush()
        latest = await db.scalar(select(DocumentVersion).where(
            DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version.desc()).limit(1))
        # Only a completed matching version is safe to skip.
        if latest and latest.sha256 == digest and latest.status == "extracted":
            return {"action": "unchanged", "document_id": doc.id,
                    "version_id": latest.id, "version": latest.version,
                    "sha256": digest, "blocks": 0}
        version_num = (latest.version + 1) if latest else 1
        version_id = str(uuid4())
        key = f"tenants/{doc.id}/versions/{version_id}/{digest}{suffix}"
        version = DocumentVersion(id=version_id, document_id=doc.id,
                                  version=version_num, sha256=digest,
                                  storage_key=key, status="uploading")
        job = IngestionJob(version_id=version_id, stage="extraction", status="pending")
        db.add_all([version, job])
        await db.flush()
        try:
            await asyncio.to_thread(upload_bytes, key, data,
                                    file.content_type or "application/octet-stream")
            # Only publish the new version after object upload and extraction succeeded.
            version.status = "extracted"
            job.status = "completed"
            doc.filename = filename
            doc.active_version_id = version_id
            doc.status = "extracted"
        except Exception:
            # Database transaction rolls back; best-effort cleanup of orphaned object.
            try:
                await asyncio.to_thread(delete_object, key)
            except Exception:
                pass
            raise
    return {"action": "created" if version_num == 1 else "updated",
            "document_id": doc.id, "version_id": version_id,
            "version": version_num, "sha256": digest, "blocks": len(blocks)}
