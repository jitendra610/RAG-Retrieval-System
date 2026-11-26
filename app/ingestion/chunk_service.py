"""
Service for chunking and persisting document text.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.chunker import chunk_text
from app.ingestion.chunk_repository import ChunkRepository


async def process_document_text(
    session: AsyncSession,
    version_id: str,
    document_text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
    page_number: int | None = None,
) -> int:
    """
    Split document text and persist chunks.

    Transaction is managed by the caller.
    """

    chunks = chunk_text(
        text=document_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        page_number=page_number,
    )

    repository = ChunkRepository(session)

    count = await repository.save_chunks(
        version_id=version_id,
        chunks=chunks,
    )

    return count