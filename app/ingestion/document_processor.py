
"""
Read an existing document from MinIO,
extract text, apply block-aware chunking,
and save chunks in PostgreSQL.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.ingestion.storage import client as minio_client
from app.ingestion.extract import extract
from app.ingestion.block_chunker import chunk_blocks
from app.ingestion.chunk_repository import ChunkRepository


async def process_document_version(
    session: AsyncSession,
    version_id: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> int:

    # Step 1: Get document metadata from PostgreSQL
    result = await session.execute(
        text("""
            SELECT
                v.storage_key,
                d.filename
            FROM document_versions v
            JOIN documents d
                ON d.id = v.document_id
            WHERE v.id = :version_id
        """),
        {"version_id": version_id},
    )

    document = result.mappings().one_or_none()

    if document is None:
        raise ValueError(
            f"Document version not found: {version_id}"
        )

    # Step 2: Download original file from MinIO
    cfg = get_settings()
    storage = minio_client()

    def download_file():
        response = storage.get_object(
            cfg.minio_bucket,
            document["storage_key"],
        )

        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    file_bytes = await asyncio.to_thread(download_file)

    # Step 3: Extract paragraphs and tables
    blocks = await asyncio.to_thread(
        extract,
        document["filename"],
        file_bytes,
    )

    # Step 4: Apply block-aware chunking
    chunks = chunk_blocks(
        blocks=blocks,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    if not chunks:
        raise ValueError(
            f"No text chunks generated for version: {version_id}"
        )

    # Step 5: Persist chunks in PostgreSQL
    repository = ChunkRepository(session)

    saved_count = await repository.save_chunks(
        version_id=version_id,
        chunks=chunks,
    )

    return saved_count
