from app.ingestion.chunker import (
    TextChunk,
    chunk_text,
)
from app.ingestion.table_chunker import chunk_table
from app.ingestion.extract import ExtractedBlock


def chunk_blocks(
    blocks: list[ExtractedBlock],
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[TextChunk]:

    all_chunks = []

    for block in blocks:

        if block.kind == "table":
            chunks = chunk_table(
                table_text=block.text,
                chunk_size=chunk_size,
                page_number=block.page_number,
            )
        else:
            chunks = chunk_text(
                text=block.text,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                page_number=block.page_number,
            )

        for chunk in chunks:
            chunk.chunk_index = len(all_chunks)
            all_chunks.append(chunk)

    return all_chunks