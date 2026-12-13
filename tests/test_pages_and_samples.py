import io
from pathlib import Path

from app.models import Candidate, Resume

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_resumes"


def test_all_public_and_authenticated_pages_render(client, create_user):
    for public_url in ["/", "/login", "/register", "/about"]:
        resp = client.get(public_url)
        assert resp.status_code == 200

    create_user("UI Tester", "ui@example.com", "Password123!")
    client.post("/login", data={"email": "ui@example.com", "password": "Password123!"})

    for auth_url in [
        "/dashboard",
        "/upload",
        "/resumes",
        "/candidates",
        "/search",
        "/analytics",
        "/settings",
        "/about",
    ]:
        resp = client.get(auth_url)
        assert resp.status_code == 200


def test_parse_all_fictional_sample_resumes(client, create_user, app):
    create_user("Sample Tester", "samples@example.com", "Password123!")
    client.post("/login", data={"email": "samples@example.com", "password": "Password123!"})

    sample_files = sorted(
        p for p in SAMPLE_DIR.iterdir() if p.suffix.lower() in {".pdf", ".docx"}
    )
    assert len(sample_files) == 5

    for sample_path in sample_files:
        raw_bytes = sample_path.read_bytes()
        resp = client.post(
            "/upload",
            data={"resumes": (io.BytesIO(raw_bytes), sample_path.name)},
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        assert resp.status_code == 200, f"Failed on {sample_path.name}: {resp.data}"
        result = resp.get_json()["results"][0]
        assert result["status"] == "success"
        assert result["candidate_name"] is not None
        assert result["skills_count"] >= 4

    with app.app_context():
        assert Resume.query.count() == 5
        assert Candidate.query.count() == 5
