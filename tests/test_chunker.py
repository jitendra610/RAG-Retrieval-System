import pytest

from app.ingestion.chunker import chunk_text


def test_chunk_text():
    text = "Investment risk and diversification. " * 100

    chunks = chunk_text(
        text=text,
        chunk_size=200,
        chunk_overlap=50,
    )

    assert len(chunks) > 1
    assert all(len(chunk.content) <= 200 for chunk in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_empty_text():
    chunks = chunk_text("")

    assert chunks == []


def test_page_number():
    chunks = chunk_text(
        text="Investment policy document",
        page_number=3,
    )

    assert len(chunks) == 1
    assert chunks[0].page_number == 3


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        chunk_text(
            text="Hello",
            chunk_size=0,
        )


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text(
            text="Hello",
            chunk_size=100,
            chunk_overlap=100,
        )