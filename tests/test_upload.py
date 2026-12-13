import io

from app.models import Candidate, Resume
from tests.conftest import make_docx_bytes, make_pdf_bytes, make_scanned_pdf_bytes


def _login(client, create_user, email="uploader@example.com"):
    create_user("Uploader", email, "Password123!")
    client.post("/login", data={"email": email, "password": "Password123!"})


def test_upload_valid_pdf_and_docx(client, create_user, app):
    _login(client, create_user)

    pdf_bytes = make_pdf_bytes(
        [
            "Kavya Nair",
            "kavya.nair@example.com | +91 98765 11223",
            "TECHNICAL SKILLS",
            "Python, Flask, PostgreSQL, Docker",
            "EDUCATION",
            "B.Tech in Computer Science, NIT Surathkal, 2021 - 2025",
        ]
    )
    resp_pdf = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(pdf_bytes), "kavya_resume.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert resp_pdf.status_code == 200
    payload = resp_pdf.get_json()
    assert payload["success_count"] == 1
    assert payload["results"][0]["status"] == "success"
    assert payload["results"][0]["candidate_name"] == "Kavya Nair"

    docx_bytes = make_docx_bytes(
        paragraphs=[
            "Siddharth Rao",
            "siddharth.rao@example.com | +91 99887 66554",
            "TECHNICAL SKILLS",
            "JavaScript, React, Node.js, MongoDB",
        ]
    )
    resp_docx = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(docx_bytes), "siddharth_resume.docx")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert resp_docx.status_code == 200
    assert resp_docx.get_json()["results"][0]["status"] == "success"

    with app.app_context():
        assert Resume.query.count() == 2
        assert Candidate.query.count() == 2


def test_reject_invalid_empty_and_duplicate_files(client, create_user):
    _login(client, create_user)

    # Unsupported extension
    bad_ext = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert bad_ext.status_code == 400
    assert bad_ext.get_json()["results"][0]["status"] == "error"

    # Empty file
    empty_pdf = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(b""), "empty.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert empty_pdf.status_code == 400
    assert "empty" in empty_pdf.get_json()["results"][0]["message"].lower()

    # Valid upload followed by duplicate upload
    valid = make_pdf_bytes(["Neha Joshi", "neha.joshi@example.com", "Skills: Python"])
    first = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(valid), "neha.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert first.status_code == 200

    dup = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(valid), "neha_copy.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert dup.status_code == 400
    assert dup.get_json()["results"][0]["status"] == "duplicate"


def test_scanned_pdf_returns_clear_ocr_message(client, create_user, app):
    _login(client, create_user)
    scanned = make_scanned_pdf_bytes()
    resp = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(scanned), "scanned_resume.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    assert resp.status_code == 400
    result = resp.get_json()["results"][0]
    assert result["status"] == "ocr_required"
    assert "OCR is not supported" in result["message"]

    with app.app_context():
        assert Candidate.query.count() == 0


def test_resume_preview_download_and_delete(client, create_user, app):
    _login(client, create_user)
    pdf_bytes = make_pdf_bytes(["Devika Menon", "devika@example.com", "Skills: Java, MySQL"])
    up = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(pdf_bytes), "devika.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    resume_id = up.get_json()["results"][0]["resume_id"]

    preview = client.get(f"/resumes/{resume_id}/preview")
    assert preview.status_code == 200
    assert "Devika Menon" in preview.get_json()["extracted_text"]

    download = client.get(f"/resumes/{resume_id}/download")
    assert download.status_code == 200
    assert download.data.startswith(b"%PDF-")

    delete = client.post(f"/resumes/{resume_id}/delete", follow_redirects=True)
    assert delete.status_code == 200
    with app.app_context():
        assert Resume.query.count() == 0
        assert Candidate.query.count() == 0
