import io

from tests.conftest import make_pdf_bytes


def test_database_search_filters_and_analytics(client, create_user):
    create_user("Search User", "searcher@example.com", "Password123!")
    client.post("/login", data={"email": "searcher@example.com", "password": "Password123!"})

    cand1 = make_pdf_bytes(
        [
            "Aditi Verma",
            "aditi.verma@example.com | +91 90000 11111",
            "TECHNICAL SKILLS",
            "Python, TensorFlow, spaCy, PostgreSQL, React",
            "EDUCATION",
            "M.Tech in AI, IIT Bombay, 2023 - 2025",
        ]
    )
    cand2 = make_pdf_bytes(
        [
            "Rahul Nair",
            "rahul.nair@example.com | +91 90000 22222",
            "TECHNICAL SKILLS",
            "Java, Angular, MySQL, Docker",
            "EDUCATION",
            "B.Tech in Computer Science, NIT Trichy, 2020 - 2024",
        ]
    )

    client.post(
        "/upload",
        data={"resumes": (io.BytesIO(cand1), "aditi.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )
    client.post(
        "/upload",
        data={"resumes": (io.BytesIO(cand2), "rahul.pdf")},
        content_type="multipart/form-data",
        headers={"Accept": "application/json"},
    )

    # Keyword search by name/college
    res_q = client.get("/api/search?q=IIT+Bombay").get_json()
    assert res_q["total"] == 1
    assert res_q["candidates"][0]["full_name"] == "Aditi Verma"

    # Filter by programming language + database
    res_lang = client.get("/api/search?prog_lang=Java&database=MySQL").get_json()
    assert res_lang["total"] == 1
    assert res_lang["candidates"][0]["full_name"] == "Rahul Nair"

    # Filter by AI/ML skill + education level + graduation year
    res_ml = client.get(
        "/api/search?ai_ml=TensorFlow&education_level=Master%27s&graduation_year=2025"
    ).get_json()
    assert res_ml["total"] == 1
    assert res_ml["candidates"][0]["full_name"] == "Aditi Verma"

    # Search HTML page renders cleanly
    html_search = client.get("/search?prog_lang=Python")
    assert html_search.status_code == 200
    assert b"Aditi Verma" in html_search.data
    assert b"Rahul Nair" not in html_search.data

    # Dashboard & Analytics API return real DB stats
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"Aditi Verma" in dash.data or b"aditi.pdf" in dash.data

    charts = client.get("/api/analytics/charts")
    assert charts.status_code == 200
    chart_json = charts.get_json()
    assert sum(chart_json["upload_activity"]["values"]) == 2
    assert len(chart_json["top_skills"]["labels"]) > 0
    assert len(chart_json["skill_categories"]["labels"]) > 0
