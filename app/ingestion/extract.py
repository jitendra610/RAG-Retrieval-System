
"""
Format-specific document extraction.
No network calls or database writes.
"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import pymupdf
from docx import Document as WordDocument
from openpyxl import load_workbook
import xlrd


SUPPORTED = {
    ".pdf", ".docx", ".xlsx",
    ".xls", ".txt", ".md"
}


class ExtractionError(ValueError):
    pass


@dataclass(frozen=True)
class ExtractedBlock:
    text: str
    kind: str
    source: str
    page_number: int | None = None


def extract_pdf(
    filename: str,
    data: bytes,
) -> list[ExtractedBlock]:
    """
    Extract text and tables from a PDF.

    Preserve:
    - Page numbers
    - Table rows
    - Source information
    """

    blocks = []

    with pymupdf.open(
        stream=data,
        filetype="pdf"
    ) as pdf:

        for page_index, page in enumerate(pdf):

            page_number = page_index + 1

            # 1. Detect tables on this page
            tables = page.find_tables()

            table_bboxes = []

            for table_index, table in enumerate(
                tables.tables, start=1
            ):

                rows = table.extract()

                table_lines = []

                for row in rows:

                    values = [
                        str(cell).strip()
                        if cell is not None else ""
                        for cell in row
                    ]

                    if any(values):
                        table_lines.append(
                            " | ".join(values)
                        )

                if table_lines:

                    blocks.append(
                        ExtractedBlock(
                            text="\n".join(table_lines),
                            kind="table",
                            source=(
                                f"{filename}:page:{page_number}"
                                f":table:{table_index}"
                            ),
                            page_number=page_number,
                        )
                    )

                    table_bboxes.append(
                        pymupdf.Rect(table.bbox)
                    )

            # 2. Extract non-table text
            text_blocks = page.get_text("blocks", sort=True)

            for item in text_blocks:

                # PyMuPDF block coordinates
                block_rect = pymupdf.Rect(item[:4])
                block_text = item[4].strip()

                if not block_text:
                    continue

                # Skip text already extracted as a table
                overlaps_table = any(
                    block_rect.intersects(table_rect)
                    for table_rect in table_bboxes
                )

                if overlaps_table:
                    continue

                blocks.append(
                    ExtractedBlock(
                        text=block_text,
                        kind="paragraph",
                        source=filename,
                        page_number=page_number,
                    )
                )

    return blocks


def extract(filename: str, data: bytes) -> list[ExtractedBlock]:

    suffix = Path(filename).suffix.lower()

    if suffix not in SUPPORTED:
        raise ExtractionError(
            f"Unsupported format: {suffix}"
        )

    try:

        # ---------------------------------
        # 1. TXT and Markdown extraction
        # ---------------------------------
        if suffix in {".txt", ".md"}:

            blocks = [
                ExtractedBlock(
                    text=data.decode("utf-8-sig"),
                    kind="text",
                    source=filename
                )
            ]

        # ---------------------------------
        # 2. PDF extraction
        # ---------------------------------
        elif suffix == ".pdf":


            blocks = extract_pdf(
                filename=filename,
                data=data,
            )
            

        # ---------------------------------
        # 3. DOCX extraction
        # ---------------------------------
        elif suffix == ".docx":

            doc = WordDocument(BytesIO(data))

            blocks = []

            # Extract paragraphs
            for paragraph in doc.paragraphs:

                if paragraph.text.strip():

                    blocks.append(
                        ExtractedBlock(
                            text=paragraph.text,
                            kind="paragraph",
                            source=filename
                        )
                    )

            # Extract tables
            for table_idx, table in enumerate(
                doc.tables, 1
            ):

                rows = []

                for row in table.rows:

                    row_values = [
                        cell.text.strip()
                        for cell in row.cells
                    ]

                    rows.append(
                        " | ".join(row_values)
                    )

                if rows:

                    table_text = "\n".join(rows)

                    blocks.append(
                        ExtractedBlock(
                            text=table_text,
                            kind="table",
                            source=f"{filename}:table:{table_idx}"
                        )
                    )

        # ---------------------------------
        # 4. XLSX extraction
        # ---------------------------------
        elif suffix == ".xlsx":

            book = load_workbook(
                BytesIO(data),
                read_only=True,
                data_only=True
            )

            try:

                blocks = []

                for sheet in book.worksheets:

                    rows = []

                    for row in sheet.iter_rows(
                        values_only=True
                    ):

                        row_values = [
                            "" if value is None
                            else str(value)
                            for value in row
                        ]

                        if any(value.strip() for value in row_values):

                            rows.append(
                                " | ".join(row_values)
                            )

                    if rows:

                        blocks.append(
                            ExtractedBlock(
                                text="\n".join(rows),
                                kind="table",
                                source=f"{filename}:{sheet.title}"
                            )
                        )

            finally:
                book.close()

        # ---------------------------------
        # 5. XLS extraction
        # ---------------------------------
        else:

            book = xlrd.open_workbook(
                file_contents=data
            )

            blocks = []

            for sheet in book.sheets():

                rows = []

                for i in range(sheet.nrows):

                    row_values = [
                        str(value)
                        for value in sheet.row_values(i)
                    ]

                    if any(value.strip() for value in row_values):

                        rows.append(
                            " | ".join(row_values)
                        )

                if rows:

                    blocks.append(
                        ExtractedBlock(
                            text="\n".join(rows),
                            kind="table",
                            source=f"{filename}:{sheet.name}"
                        )
                    )

    except ExtractionError:
        raise

    except Exception as exc:

        raise ExtractionError(
            f"Unable to extract {suffix} document"
        ) from exc

    # ---------------------------------
    # 6. Clean extracted blocks
    # ---------------------------------
    blocks = [
        ExtractedBlock(
            text=block.text.strip(),
            kind=block.kind,
            source=block.source,
            page_number=block.page_number
        )
        for block in blocks
        if block.text.strip()
    ]

    # ---------------------------------
    # 7. Empty document validation
    # ---------------------------------
    if not blocks:

        raise ExtractionError(
            "Document has no extractable text. "
            "Scanned PDFs may require OCR."
        )

    return blocks
