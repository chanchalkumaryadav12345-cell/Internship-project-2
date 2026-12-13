import io
from pathlib import Path
import sys

from docx import Document
import pytest
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db as _db
from app.models import User


@pytest.fixture()
def app(tmp_path):
    """Create a fresh isolated Flask app instance with its own DB and upload directory."""
    test_db = tmp_path / "test_resume_parser.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    flask_app = create_app("testing")
    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{test_db.as_posix()}",
        UPLOAD_FOLDER=str(upload_dir),
    )

    with flask_app.app_context():
        _db.drop_all()
        _db.create_all()
        yield flask_app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def create_user(app):
    def _make(name: str, email: str, password: str = "StrongPass123!") -> User:
        with app.app_context():
            user = User(name=name, email=email.lower())
            user.set_password(password)
            _db.session.add(user)
            _db.session.commit()
            return _db.session.get(User, user.id)

    return _make


def make_pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    y = 750
    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(50, y, line)
        y -= 16
    c.save()
    return buf.getvalue()


def make_scanned_pdf_bytes() -> bytes:
    """Create a valid PDF containing vector graphics only (zero text layer)."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    c.rect(50, 600, 300, 120, stroke=1, fill=1)
    c.showPage()
    c.save()
    return buf.getvalue()


def make_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
