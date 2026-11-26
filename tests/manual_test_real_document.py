import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine
from app.ingestion.document_processor import process_document_version
from app.ingestion.chunk_repository import ChunkRepository


async def main():

    async with engine.begin() as connection:
        async with AsyncSession(bind=connection) as session:

            # Find the most recently uploaded document version
            result = await session.execute(
                text("""
                    SELECT id
                    FROM document_versions
                    ORDER BY created_at DESC
                    LIMIT 1
                """)
            )

            version_id = result.scalar_one_or_none()

            if version_id is None:
                print("No uploaded document found")
                return

            print("Processing version:", version_id)

            count = await process_document_version(
                session=session,
                version_id=version_id,
                chunk_size=500,
                chunk_overlap=100,
            )

            print("Chunks saved:", count)

            repository = ChunkRepository(session)

            chunks = await repository.get_chunks(version_id)

            for chunk in chunks:
                print(
                    f"Chunk {chunk['chunk_index']}: "
                    f"{chunk['content'][:100]}"
                )

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())