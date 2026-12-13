from app.services.contact_extractor import extract_email, extract_phone
from app.services.education_extractor import extract_education
from app.services.experience_extractor import (
    extract_certifications,
    extract_experience,
    extract_projects,
)
from app.services.name_extractor import extract_name
from app.services.nlp_processor import analyze_text
from app.services.skill_extractor import extract_skills
from app.services.text_cleaner import clean_text, split_sections


def test_phrase_aware_skill_extraction_avoids_false_positives():
    # Contains CSS, React, Docker, Scikit-learn, JavaScript, PostgreSQL — should NOT match C, Java, SQL, R, or Go
    sample = (
        "Technical Skills: Python, JavaScript, CSS, React, Docker, "
        "PostgreSQL, Scikit-learn, TensorFlow, spaCy, Git.\n"
        "Summary: I go to hackathons and work on web apps."
    )
    skills = extract_skills(sample)
    names = {s.name for s in skills}
    cats = {s.name: s.category for s in skills}

    assert "Python" in names
    assert "JavaScript" in names
    assert "CSS" in names
    assert "PostgreSQL" in names
    assert "Scikit-learn" in names
    assert "spaCy" in names

    # Must NOT produce false partial matches
    assert "C" not in names
    assert "Java" not in names
    assert "SQL" not in names
    assert "Go" not in names
    assert "R" not in names

    assert cats["Python"] == "Programming Languages"
    assert cats["React"] == "Web Technologies"
    assert cats["PostgreSQL"] == "Databases"
    assert cats["Docker"] == "Tools"
    assert cats["TensorFlow"] == "AI / ML"


def test_explicit_c_cpp_go_matching():
    sample = "Languages: C, C++, Go, SQL, R"
    names = {s.name for s in extract_skills(sample)}
    assert {"C", "C++", "Go", "SQL", "R"}.issubset(names)


def test_contact_name_education_experience_extraction():
    raw_resume = """
    Arjun Narayanan
    arjun.narayanan@example.com | +91 98450 12345

    EDUCATION
    B.Tech in Computer Science and Engineering
    National Institute of Technology Calicut, 2021 - 2025

    WORK EXPERIENCE
    Software Engineering Intern | ByteCraft Solutions | May 2024 - July 2024
    - Built Flask microservices and PostgreSQL search endpoints.

    PROJECTS
    Resume Intelligence Engine: Built with Python, spaCy, and Bootstrap.

    CERTIFICATIONS
    - AWS Certified Cloud Practitioner
    """
    cleaned = clean_text(raw_resume)
    sections = split_sections(cleaned)
    nlp_res = analyze_text(cleaned)

    email = extract_email(cleaned)
    phone = extract_phone(cleaned)
    name = extract_name(cleaned, nlp_result=nlp_res, email=email)
    edu = extract_education(cleaned, sections=sections, nlp_result=nlp_res)
    exp = extract_experience(cleaned, sections=sections, nlp_result=nlp_res)
    projects = extract_projects(cleaned, sections=sections)
    certs = extract_certifications(cleaned, sections=sections)

    assert email == "arjun.narayanan@example.com"
    assert phone == "+91 98450 12345"
    assert name == "Arjun Narayanan"
    assert edu.degree is not None and "B.Tech" in edu.degree
    assert edu.college is not None and "Technology Calicut" in edu.college
    assert edu.graduation_year == 2025
    assert edu.education_level == "Bachelor's"
    assert exp is not None and "ByteCraft Solutions" in exp
    assert len(projects) == 1
    assert projects[0].title == "Resume Intelligence Engine"
    assert certs == ["AWS Certified Cloud Practitioner"]


def test_phone_rejects_graduation_year_range():
    text = "Education: B.Tech Computer Science (2020-2024)"
    assert extract_phone(text) is None
