import pytest

from app.services.docx_parser import extract_text_from_docx
from app.services.pdf_parser import DocumentParseError
from tests.conftest import make_docx_bytes


def test_extract_text_from_docx_paragraphs_and_tables(tmp_path):
    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(
        make_docx_bytes(
            paragraphs=["Sneha Menon", "sneha.menon@example.com"],
            table_rows=[["Skills", "Python, Django, MySQL"]],
        )
    )
    result = extract_text_from_docx(docx_path)
    assert result.file_type == "docx"
    assert "Sneha Menon" in result.text
    assert "Django" in result.text


def test_empty_docx_raises_error(tmp_path):
    empty_docx = tmp_path / "empty.docx"
    empty_docx.write_bytes(b"")
    with pytest.raises(DocumentParseError, match="empty"):
        extract_text_from_docx(empty_docx)


def test_invalid_docx_raises_error(tmp_path):
    bad_docx = tmp_path / "invalid.docx"
    bad_docx.write_bytes(b"not a valid zip or docx file")
    with pytest.raises(DocumentParseError, match="Invalid or corrupted DOCX"):
        extract_text_from_docx(bad_docx)
