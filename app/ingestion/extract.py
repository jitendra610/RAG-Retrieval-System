"""Format-specific extraction. No network calls or database writes."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import fitz
from docx import Document as WordDocument
from openpyxl import load_workbook
import xlrd

SUPPORTED = {".pdf", ".docx", ".xlsx", ".xls", ".txt", ".md"}

class ExtractionError(ValueError):
    pass

@dataclass(frozen=True)
class ExtractedBlock:
    text: str
    kind: str
    source: str
    page_number: int | None = None


def extract(filename: str, data: bytes) -> list[ExtractedBlock]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ExtractionError(f"Unsupported format: {suffix}")
    try:
        if suffix in {".txt", ".md"}:
            blocks = [ExtractedBlock(data.decode("utf-8-sig"), "text", filename)]
        elif suffix == ".pdf":
            with fitz.open(stream=data, filetype="pdf") as pdf:
                blocks = [ExtractedBlock(page.get_text(sort=True), "page", filename, i + 1)
                          for i, page in enumerate(pdf)]
        elif suffix == ".docx":
            doc = WordDocument(BytesIO(data))
            blocks = [ExtractedBlock(p.text, "paragraph", filename)
                      for p in doc.paragraphs if p.text.strip()]
            for table_idx, table in enumerate(doc.tables, 1):
                rows = [" | ".join(c.text for c in row.cells) for row in table.rows]
                blocks.append(ExtractedBlock("\n".join(rows), "table", f"{filename}:table:{table_idx}"))
        elif suffix == ".xlsx":
            book = load_workbook(BytesIO(data), read_only=True, data_only=True)
            try:
                blocks = []
                for sheet in book.worksheets:
                    rows = [" | ".join("" if v is None else str(v) for v in row)
                            for row in sheet.iter_rows(values_only=True)]
                    blocks.append(ExtractedBlock("\n".join(rows), "table", f"{filename}:{sheet.title}"))
            finally:
                book.close()
        else:
            book = xlrd.open_workbook(file_contents=data)
            blocks = []
            for sheet in book.sheets():
                rows = [" | ".join(str(v) for v in sheet.row_values(i))
                        for i in range(sheet.nrows)]
                blocks.append(ExtractedBlock("\n".join(rows), "table", f"{filename}:{sheet.name}"))
    except Exception as exc:
        # Convert parser failures into safe client errors; log internal details separately.
        raise ExtractionError(f"Unable to extract {suffix} document") from exc
    blocks = [ExtractedBlock(b.text.strip(), b.kind, b.source, b.page_number)
              for b in blocks if b.text.strip()]
    if not blocks:
        raise ExtractionError("Document has no extractable text (scanned PDFs require OCR)")
    return blocks
