import asyncio

from app.db.session import engine
from app.ingestion.chunk_service import process_document_text
from app.ingestion.chunk_repository import ChunkRepository


# Replace with an existing version ID from PostgreSQL.
VERSION_ID = "de40c2f1-49af-4ce5-870a-7ed43f597faf"


async def main():

    sample_text = """
    Investment Policy

    The bank provides investment services to customers
    based on their financial objectives.

    Risk Assessment

    Every customer must complete a risk assessment
    before receiving investment recommendations.

    Diversification

    Investment portfolios should be diversified
    across suitable asset classes.

    Compliance

    All recommendations must comply with applicable
    regulations and internal policies.
    """ * 5

    async with engine.begin() as connection:
        # Bind an AsyncSession to the existing transaction.
        from sqlalchemy.ext.asyncio import AsyncSession

        async with AsyncSession(
            bind=connection,
            expire_on_commit=False,
        ) as session:

            count = await process_document_text(
                session=session,
                version_id=VERSION_ID,
                document_text=sample_text,
                chunk_size=300,
                chunk_overlap=50,
            )

            print(f"Saved {count} chunks")

            repository = ChunkRepository(session)

            chunks = await repository.get_chunks(
                version_id=VERSION_ID
            )

            for chunk in chunks:
                print(
                    f"Chunk {chunk['chunk_index']}: "
                    f"{chunk['content'][:100]}"
                )

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())