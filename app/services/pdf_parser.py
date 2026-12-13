from dataclasses import dataclass
from pathlib import Path
import pdfplumber


class DocumentParseError(Exception):
    """Base error raised when a resume document cannot be parsed."""


class ScannedPDFError(DocumentParseError):
    """Raised when a PDF contains pages with no extractable text (likely scanned)."""


@dataclass
class ExtractedDocument:
    """Container for extracted document text and metadata."""

    text: str
    page_count: int
    file_type: str


def extract_text_from_pdf(file_path: str | Path) -> ExtractedDocument:
    """Extract readable text from a PDF file using pdfplumber.

    Raises:
        DocumentParseError: If the file is missing, empty, or corrupted.
        ScannedPDFError: If the PDF has pages but yields no extractable text.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentParseError("PDF file could not be found on disk.")

    if path.stat().st_size == 0:
        raise DocumentParseError("The uploaded PDF file is empty (0 bytes).")

    # Basic PDF signature check before opening
    with path.open("rb") as fh:
        header = fh.read(5)
    if header != b"%PDF-":
        raise DocumentParseError(
            "Invalid or corrupted PDF file: missing PDF header signature."
        )

    pages_text: list[str] = []
    try:
        with pdfplumber.open(path) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise DocumentParseError("The PDF file contains no pages.")

            for page in pdf.pages:
                text = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                if text.strip():
                    pages_text.append(text.strip())
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(
            f"Could not read the PDF file (it may be corrupted or encrypted): {exc}"
        ) from exc

    combined = "\n\n".join(pages_text).strip()
    if not combined:
        raise ScannedPDFError(
            "No extractable text was found in this PDF. It appears to be a scanned "
            "or image-based PDF; OCR is not supported unless an optional OCR module is configured."
        )

    return ExtractedDocument(text=combined, page_count=page_count, file_type="pdf")
