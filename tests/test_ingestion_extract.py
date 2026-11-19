from io import BytesIO
import pytest
from docx import Document
from openpyxl import Workbook
from app.ingestion.extract import extract, ExtractionError

def test_text():
    assert extract("hello.txt", b"Hello world")[0].text == "Hello world"

def test_empty_text():
    with pytest.raises(ExtractionError):
        extract("empty.txt", b"  ")

def test_docx():
    doc = Document(); doc.add_paragraph("Policy document")
    stream = BytesIO(); doc.save(stream)
    assert "Policy document" in extract("a.docx", stream.getvalue())[0].text

def test_xlsx():
    book = Workbook(); book.active.append(["name", "value"])
    stream = BytesIO(); book.save(stream)
    assert "name | value" in extract("a.xlsx", stream.getvalue())[0].text
