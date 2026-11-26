"""
PostgreSQL repository for document chunks.
"""

from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.chunker import TextChunk


class ChunkRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_chunks(
        self,
        version_id: str,
        chunks: list[TextChunk],
    ) -> int:
        """
        Save chunks for one document version.

        Replaces the existing chunks atomically within
        the caller's database transaction.

        Returns:
            Number of chunks saved.
        """

        # Lock the parent version row to serialize
        # cooperating writers for this version.
        result = await self.session.execute(
            text("""
                SELECT id
                FROM document_versions
                WHERE id = :version_id
                FOR UPDATE
            """),
            {"version_id": version_id},
        )

        if result.scalar_one_or_none() is None:
            raise ValueError(
                f"Document version not found: {version_id}"
            )

        # Delete previous chunks belonging to this version.
        await self.session.execute(
            text("""
                DELETE FROM document_chunks
                WHERE version_id = :version_id
            """),
            {"version_id": version_id},
        )

        if not chunks:
            return 0

        # Prepare rows for bulk insertion.
        rows = [
            {
                "id": str(uuid4()),
                "version_id": version_id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "page_number": chunk.page_number,
                "vector_id": None,
            }
            for chunk in chunks
        ]

        await self.session.execute(
            text("""
                INSERT INTO document_chunks (
                    id,
                    version_id,
                    chunk_index,
                    content,
                    page_number,
                    vector_id
                )
                VALUES (
                    :id,
                    :version_id,
                    :chunk_index,
                    :content,
                    :page_number,
                    :vector_id
                )
            """),
            rows,
        )

        return len(rows)

    async def get_chunks(
        self,
        version_id: str,
    ):
        """
        Retrieve chunks in their original order.
        """

        result = await self.session.execute(
            text("""
                SELECT
                    id,
                    version_id,
                    chunk_index,
                    content,
                    page_number,
                    vector_id
                FROM document_chunks
                WHERE version_id = :version_id
                ORDER BY chunk_index
            """),
            {"version_id": version_id},
        )

        return result.mappings().all()