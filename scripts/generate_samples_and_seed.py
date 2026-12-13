"""Generate fictional sample resumes (PDF & DOCX) and optionally seed the database."""

import hashlib
import os
from pathlib import Path
import sys
import uuid

from docx import Document
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

SAMPLE_PROFILES = [
    {
        "filename": "ananya_sharma_ml_engineer.pdf",
        "format": "pdf",
        "lines": [
            "Ananya Sharma",
            "ananya.sharma.demo@example.com | +91 98765 43210 | Bengaluru, India",
            "",
            "PROFESSIONAL SUMMARY",
            "B.Tech Computer Science graduate specializing in Machine Learning, NLP, and scalable Python backends.",
            "",
            "TECHNICAL SKILLS",
            "Programming Languages: Python, C++, JavaScript, SQL",
            "AI / ML: Machine Learning, Deep Learning, NLP, TensorFlow, PyTorch, Scikit-learn, spaCy, Pandas, NumPy",
            "Databases: PostgreSQL, MongoDB, MySQL",
            "Web & Tools: Flask, FastAPI, Docker, Git, GitHub, Linux",
            "",
            "EDUCATION",
            "B.Tech in Computer Science and Engineering",
            "National Institute of Technology Karnataka, 2021 - 2025",
            "CGPA: 9.1/10",
            "",
            "WORK EXPERIENCE",
            "Machine Learning Intern | Acme AI Labs | May 2024 - July 2024",
            "- Built an NLP document classification microservice using spaCy and FastAPI.",
            "- Reduced inference latency by 35% through batch tokenization and PostgreSQL caching.",
            "",
            "PROJECTS",
            "Automated Resume Screener: Built a Flask and spaCy NER pipeline to parse PDF resumes into PostgreSQL.",
            "Sentiment Analytics Engine: Trained a PyTorch transformer model for customer feedback classification.",
            "",
            "CERTIFICATIONS",
            "- AWS Certified Cloud Practitioner",
            "- Deep Learning Specialization (Coursera)",
        ],
    },
    {
        "filename": "rohan_verma_fullstack.docx",
        "format": "docx",
        "lines": [
            "Rohan Verma",
            "rohan.verma.demo@example.com | +91 98111 22334 | Pune, India",
            "",
            "TECHNICAL SKILLS",
            "Languages: JavaScript, TypeScript, Python, Java, HTML, CSS",
            "Web Technologies: React, Next.js, Node.js, Express.js, Bootstrap, Tailwind CSS, REST API",
            "Databases: PostgreSQL, MongoDB, Redis",
            "Tools: Git, GitHub, Docker, VS Code, Postman, AWS",
            "",
            "EDUCATION",
            "Bachelor of Engineering in Information Technology",
            "Pune Institute of Computer Technology, 2020 - 2024",
            "",
            "WORK EXPERIENCE",
            "Software Developer Intern | CloudScale Systems | Jan 2024 - Jun 2024",
            "- Developed React and Node.js dashboard modules with PostgreSQL REST APIs.",
            "- Automated CI/CD container builds using Docker and GitHub Actions.",
            "",
            "PROJECTS",
            "DevCollab Task Board: Full-stack Kanban app built with React, Node.js, Express.js, and MongoDB.",
            "Real-Time URL Shortener: Scalable Flask and Redis link analytics service.",
            "",
            "CERTIFICATIONS",
            "- Meta Front-End Developer Professional Certificate",
            "- Docker Essentials Badge",
        ],
    },
    {
        "filename": "priya_nair_data_scientist.pdf",
        "format": "pdf",
        "lines": [
            "Priya Nair",
            "priya.nair.demo@example.com | +91 97400 55667 | Kochi, India",
            "",
            "TECHNICAL SKILLS",
            "Languages: Python, R, SQL",
            "AI / ML: Machine Learning, NLP, Scikit-learn, TensorFlow, Pandas, NumPy, LLM, LangChain",
            "Databases: PostgreSQL, SQLite, MySQL",
            "Tools: Git, GitHub, Docker, GCP, VS Code",
            "",
            "EDUCATION",
            "M.Tech in Data Science and Artificial Intelligence",
            "Indian Institute of Technology Madras, 2023 - 2025",
            "B.Tech in Computer Science, College of Engineering Trivandrum, 2019 - 2023",
            "",
            "WORK EXPERIENCE",
            "Data Science Intern | FinMetrics Analytics | May 2024 - Aug 2024",
            "- Designed credit-risk scoring models using Scikit-learn and PostgreSQL feature stores.",
            "",
            "PROJECTS",
            "Healthcare RAG Assistant: Built a LangChain and Python retrieval pipeline for clinical FAQ search.",
            "",
            "CERTIFICATIONS",
            "- Google Cloud Associate Cloud Engineer",
        ],
    },
    {
        "filename": "karthik_reddy_backend.docx",
        "format": "docx",
        "lines": [
            "Karthik Reddy",
            "karthik.reddy.demo@example.com | +91 99001 88776 | Hyderabad, India",
            "",
            "TECHNICAL SKILLS",
            "Programming: Java, Python, C, Go, SQL",
            "Web: Django, Flask, REST API, GraphQL",
            "Databases: PostgreSQL, MySQL, Oracle, Redis",
            "Tools: Git, Docker, Kubernetes, Jenkins, Linux, AWS",
            "",
            "EDUCATION",
            "B.Tech in Computer Science",
            "IIIT Hyderabad, 2020 - 2024",
            "",
            "WORK EXPERIENCE",
            "Backend Engineering Intern | FinCore Technologies | Jun 2023 - Dec 2023",
            "- Implemented high-throughput payment reconciliation workers in Java and PostgreSQL.",
            "",
            "PROJECTS",
            "Distributed Job Queue: Fault-tolerant task scheduler in Go and Redis.",
            "",
            "CERTIFICATIONS",
            "- Oracle Certified Associate Java Programmer",
        ],
    },
    {
        "filename": "meera_iyer_frontend_fresher.pdf",
        "format": "pdf",
        "lines": [
            "Meera Iyer",
            "meera.iyer.demo@example.com | +91 96200 11223 | Chennai, India",
            "",
            "TECHNICAL SKILLS",
            "Web Technologies: HTML, CSS, React, Angular, Bootstrap, Tailwind CSS, JavaScript, TypeScript",
            "Databases: Firebase, SQLite",
            "Tools: Git, GitHub, VS Code",
            "",
            "EDUCATION",
            "BCA in Computer Applications",
            "Loyola College Chennai, 2022 - 2025",
            "",
            "PROJECTS",
            "Campus Event Portal: Built responsive Angular and Firebase event registration portal.",
            "Portfolio Builder UI: Created accessible React and Tailwind CSS templates.",
            "",
            "CERTIFICATIONS",
            "- Responsive Web Design Certification (freeCodeCamp)",
        ],
    },
]


def _write_pdf(dest: Path, lines: list[str]) -> None:
    c = canvas.Canvas(str(dest), pagesize=LETTER)
    width, height = LETTER
    y = height - 50
    c.setFont("Helvetica", 10.5)
    for line in lines:
        if y < 50:
            c.showPage()
            c.setFont("Helvetica", 10.5)
            y = height - 50
        if line and line.isupper() and len(line) < 40:
            c.setFont("Helvetica-Bold", 11)
        elif y == height - 50:
            c.setFont("Helvetica-Bold", 14)
        else:
            c.setFont("Helvetica", 10)
        c.drawString(48, y, line)
        y -= 16
    c.save()


def _write_docx(dest: Path, lines: list[str]) -> None:
    doc = Document()
    for idx, line in enumerate(lines):
        if idx == 0:
            doc.add_heading(line, level=1)
        elif line and line.isupper() and len(line) < 40:
            doc.add_heading(line, level=2)
        elif line:
            doc.add_paragraph(line)
    doc.save(str(dest))


def generate_sample_files(output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for profile in SAMPLE_PROFILES:
        dest = output_dir / profile["filename"]
        if profile["format"] == "pdf":
            _write_pdf(dest, profile["lines"])
        else:
            _write_docx(dest, profile["lines"])
        created.append(dest)
    return created


def seed_database(sample_dir: Path, demo_email: str, demo_password: str) -> None:
    from app import create_app
    from app.extensions import db
    from app.models import Resume, User
    from app.services.resume_pipeline import process_resume_file

    env_name = os.environ.get("FLASK_ENV", "development")
    app = create_app(env_name)
    with app.app_context():
        db.create_all()
        user = User.query.filter_by(email=demo_email).first()
        if user is None:
            user = User(name="Demo Recruiter", email=demo_email)
            user.set_password(demo_password)
            db.session.add(user)
            db.session.commit()
            print(f"Created demo user: {demo_email}")

        upload_dir = Path(app.config["UPLOAD_FOLDER"]).resolve()
        upload_dir.mkdir(parents=True, exist_ok=True)

        for file_path in sorted(sample_dir.iterdir()):
            if file_path.suffix.lower() not in {".pdf", ".docx"}:
                continue
            raw_bytes = file_path.read_bytes()
            file_hash = hashlib.sha256(raw_bytes).hexdigest()
            if Resume.query.filter_by(user_id=user.id, file_hash=file_hash).first():
                print(f"Skipping already-seeded resume: {file_path.name}")
                continue

            stored_name = f"{uuid.uuid4().hex}_{file_path.name}"
            dest = upload_dir / stored_name
            dest.write_bytes(raw_bytes)

            resume = Resume(
                user_id=user.id,
                original_filename=file_path.name,
                stored_filename=stored_name,
                file_path=str(dest),
                file_size=len(raw_bytes),
                file_type=file_path.suffix.lstrip(".").lower(),
                file_hash=file_hash,
            )
            db.session.add(resume)
            db.session.commit()
            cand = process_resume_file(resume)
            print(f"Seeded {file_path.name} -> {cand.full_name} ({len(cand.skills)} skills)")


if __name__ == "__main__":
    sample_folder = PROJECT_ROOT / "sample_resumes"
    files = generate_sample_files(sample_folder)
    print(f"Generated {len(files)} fictional sample resumes in {sample_folder}")
    if "--seed" in sys.argv:
        demo_email = os.environ.get("DEMO_USER_EMAIL", "demo@talentparse.local")
        demo_password = os.environ.get("DEMO_USER_PASSWORD", "DemoPass123!")
        seed_database(sample_folder, demo_email, demo_password)
