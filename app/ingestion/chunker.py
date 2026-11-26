"""
Text Chunking Service

Purpose:
- Split extracted text into smaller chunks
- Support configurable chunk size and overlap
- Preserve chunk order
- Prepare text for PostgreSQL and Qdrant
"""

from dataclasses import dataclass
from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class TextChunk:
    chunk_index: int
    content: str
    page_number: int | None = None


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
    page_number: int | None = None,
) -> list[TextChunk]:
    """
    Split document text into ordered chunks.

    Args:
        text: Extracted document text.
        chunk_size: Maximum number of characters per chunk.
        chunk_overlap: Number of overlapping characters.
        page_number: Optional PDF page number.

    Returns:
        List of TextChunk objects.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size"
        )

    if not text or not text.strip():
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""],
        length_function=len,
    )

    chunks = splitter.split_text(text)

    return [
        TextChunk(
            chunk_index=index,
            content=content,
            page_number=page_number,
        )
        for index, content in enumerate(chunks)
    ]