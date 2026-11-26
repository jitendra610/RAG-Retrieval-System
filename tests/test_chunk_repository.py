import pytest

from app.ingestion.chunker import TextChunk
from app.ingestion.chunk_repository import ChunkRepository


@pytest.mark.asyncio
async def test_save_chunks(db_session, test_version_id):
    """
    Requires database fixtures:
    - db_session: isolated AsyncSession
    - test_version_id: existing test document version
    """

    repository = ChunkRepository(db_session)

    chunks = [
        TextChunk(
            chunk_index=0,
            content="Investment policy overview",
            page_number=1,
        ),
        TextChunk(
            chunk_index=1,
            content="Risk assessment requirements",
            page_number=2,
        ),
    ]

    count = await repository.save_chunks(
        version_id=test_version_id,
        chunks=chunks,
    )

    assert count == 2

    stored = await repository.get_chunks(test_version_id)

    assert len(stored) == 2
    assert stored[0]["content"] == "Investment policy overview"
    assert stored[1]["page_number"] == 2