import io

from app.extensions import db
from app.models import Candidate
from tests.conftest import make_pdf_bytes


def test_candidate_profile_edit_and_user_isolation(client, create_user, app):
    create_user("Recruiter A", "recruiter_a@example.com", "Password123!")
    create_user("Recruiter B", "recruiter_b@example.com", "Password123!")

    # Login as Recruiter A and upload a candidate
    client.post("/login", data={"email": "recruiter_a@example.com", "password": "Password123!"})
    pdf_bytes = make_pdf_bytes(
        [
            "Ishaan Gupta",
            "ishaan.gupta@example.com | +91 98100 12345",
            "TECHNICAL SKILLS",
            "Python, Flask, PostgreSQL",
            "EDUCATION",
            "B.Tech in Computer Science, DTU Delhi, 2020 - 2024",
            "PROJECTS",
            "Smart Attendance System: Built face recognition app with OpenCV.",
            "CERTIFICATIONS",
            "- AWS Cloud Practitioner",
        ]
    )
    up = client.post(
        "/upload",
        data={"resumes": (io.BytesIO(pdf_bytes), "ishaan.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    data = up.get_json()["results"][0]
    cand_id = data["candidate_id"]
    resume_id = data["resume_id"]

    # Detail page renders extracted information
    detail = client.get(f"/candidates/{cand_id}")
    assert detail.status_code == 200
    assert b"Ishaan Gupta" in detail.data
    assert b"PostgreSQL" in detail.data
    assert b"Smart Attendance System" in detail.data

    # Edit candidate profile
    edit_resp = client.post(
        f"/candidates/{cand_id}/edit",
        data={
            "full_name": "Ishaan K. Gupta",
            "email": "ishaan.k@example.com",
            "phone": "+91 98100 12345",
            "degree": "B.Tech CSE",
            "college": "Delhi Technological University",
            "education_level": "Bachelor's",
            "graduation_year": "2024",
            "skills_csv": "Python, Flask, Docker",
            "education": "B.Tech CSE at DTU",
            "experience": "Backend Intern at CloudCo",
            "keywords": "Python, Backend, Flask",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Ishaan K. Gupta" in edit_resp.data
    assert b"Docker" in edit_resp.data

    with app.app_context():
        cand = db.session.get(Candidate, cand_id)
        assert cand.full_name == "Ishaan K. Gupta"
        assert {s.skill_name for s in cand.skills} == {"Python", "Flask", "Docker"}

    # Switch to Recruiter B — must NOT be able to access Recruiter A's candidate or resume
    client.post("/logout")
    client.post("/login", data={"email": "recruiter_b@example.com", "password": "Password123!"})

    assert client.get(f"/candidates/{cand_id}").status_code == 404
    assert client.post(f"/candidates/{cand_id}/edit", data={"full_name": "Hacked"}).status_code == 404
    assert client.post(f"/candidates/{cand_id}/delete").status_code == 404
    assert client.get(f"/resumes/{resume_id}/preview").status_code == 404
    assert client.get(f"/resumes/{resume_id}/download").status_code == 404
    assert client.post(f"/resumes/{resume_id}/delete").status_code == 404
