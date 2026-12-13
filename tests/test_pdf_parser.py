import pytest

from app.services.pdf_parser import (
    DocumentParseError,
    ScannedPDFError,
    extract_text_from_pdf,
)
from tests.conftest import make_pdf_bytes, make_scanned_pdf_bytes


def test_extract_text_from_valid_pdf(tmp_path):
    pdf_path = tmp_path / "valid.pdf"
    pdf_path.write_bytes(
        make_pdf_bytes(
            [
                "Vikram Desai",
                "vikram.desai@example.com",
                "Skills: Python, Flask, PostgreSQL",
            ]
        )
    )
    result = extract_text_from_pdf(pdf_path)
    assert result.file_type == "pdf"
    assert result.page_count == 1
    assert "Vikram Desai" in result.text
    assert "PostgreSQL" in result.text


def test_empty_pdf_raises_error(tmp_path):
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(DocumentParseError, match="empty"):
        extract_text_from_pdf(empty_pdf)


def test_corrupted_pdf_raises_error(tmp_path):
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\ncorrupted-binary-garbage")
    with pytest.raises(DocumentParseError):
        extract_text_from_pdf(bad_pdf)


def test_scanned_pdf_raises_ocr_notice(tmp_path):
    scanned_pdf = tmp_path / "scanned.pdf"
    scanned_pdf.write_bytes(make_scanned_pdf_bytes())
    with pytest.raises(ScannedPDFError, match="OCR is not supported"):
        extract_text_from_pdf(scanned_pdf)
