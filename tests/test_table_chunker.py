from app.ingestion.table_chunker import chunk_table


def test_table_chunking():

    table = """Employee | Year | Company
Employee A | 2022 | Company X
Employee B | 2023 | Company Y
Employee C | 2024 | Company Z
Employee D | 2025 | Company P"""

    chunks = chunk_table(
        table_text=table,
        chunk_size=85,
        page_number=2,
    )

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.content.startswith(
            "Employee | Year | Company"
        )
        assert chunk.page_number == 2

    combined = "\n".join(
        chunk.content for chunk in chunks
    )

    assert "Employee A | 2022 | Company X" in combined
    assert "Employee D | 2025 | Company P" in combined