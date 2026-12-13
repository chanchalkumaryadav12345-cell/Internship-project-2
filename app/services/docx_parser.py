from pathlib import Path
from zipfile import BadZipFile
from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from app.services.pdf_parser import DocumentParseError, ExtractedDocument


def extract_text_from_docx(file_path: str | Path) -> ExtractedDocument:
    """Extract text from paragraphs and tables of a DOCX file using python-docx.

    Raises:
        DocumentParseError: If the file is missing, empty, invalid, or has no text.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentParseError("DOCX file could not be found on disk.")

    if path.stat().st_size == 0:
        raise DocumentParseError("The uploaded DOCX file is empty (0 bytes).")

    try:
        doc = Document(str(path))
    except (BadZipFile, PackageNotFoundError, KeyError, ValueError) as exc:
        raise DocumentParseError(
            "Invalid or corrupted DOCX file. Please upload a valid .docx document."
        ) from exc
    except Exception as exc:
        raise DocumentParseError(f"Unable to parse DOCX file: {exc}") from exc

    lines: list[str] = []

    for section in doc.sections:
        for header_para in section.header.paragraphs:
            text = header_para.text.strip()
            if text and text not in lines:
                lines.append(text)

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)

    # Extract text from tables since many resumes use tabular layouts
    for table in doc.tables:
        for row in table.rows:
            row_cells = []
            seen_cell_ids = set()
            for cell in row.cells:
                # Avoid duplicate merged-cell text
                cell_id = id(cell._tc)
                if cell_id in seen_cell_ids:
                    continue
                seen_cell_ids.add(cell_id)
                cell_text = " ".join(
                    p.text.strip() for p in cell.paragraphs if p.text.strip()
                )
                if cell_text:
                    row_cells.append(cell_text)
            if row_cells:
                lines.append(" | ".join(row_cells))

    combined = "\n".join(lines).strip()
    if not combined:
        raise DocumentParseError("The uploaded DOCX file contains no extractable text.")

    return ExtractedDocument(text=combined, page_count=1, file_type="docx")
