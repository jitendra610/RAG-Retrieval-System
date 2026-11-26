from app.ingestion.chunker import TextChunk


def chunk_table(
    table_text: str,
    chunk_size: int = 500,
    page_number: int | None = None,
) -> list[TextChunk]:
    """
    Split table text while preserving complete rows
    and repeating the header in each chunk.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    lines = [
        line.strip()
        for line in table_text.splitlines()
        if line.strip()
    ]

    if not lines:
        return []

    header = lines[0]
    rows = lines[1:]

    if not rows:
        return [
            TextChunk(
                chunk_index=0,
                content=header,
                page_number=page_number,
            )
        ]

    chunks = []
    current_rows = []

    def save_chunk():
        if current_rows:
            content = "\n".join(
                [header, *current_rows]
            )
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    content=content,
                    page_number=page_number,
                )
            )

    for row in rows:
        candidate = "\n".join(
            [header, *current_rows, row]
        )

        if len(candidate) > chunk_size and current_rows:
            save_chunk()
            current_rows = [row]
        else:
            current_rows.append(row)

    save_chunk()

    return chunks