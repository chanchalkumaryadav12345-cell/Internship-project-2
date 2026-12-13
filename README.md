# TalentParse AI — Automated Resume Parser

A production-style, full-stack **Automated Resume Parser Web Application** built with **Python, Flask, spaCy NLP, pdfplumber, python-docx, Bootstrap 5, Chart.js, and PostgreSQL** for a B.Tech Computer Science internship project.

---

## 1. Project Description

**TalentParse AI** automates the ingestion, parsing, categorization, and indexing of candidate resumes uploaded in **PDF** and **DOCX** formats. Instead of manually reading unstructured resumes, recruiters and placement teams can upload resumes in bulk, extract structured candidate profiles using an NLP pipeline, store normalized records in PostgreSQL, and search or analyze talent through a SaaS-grade dashboard.

---

## 2. Problem Statement

Recruitment teams and university placement cells receive hundreds of resumes in inconsistent layouts, file formats, and formatting styles. Manual screening is slow, error-prone, and makes skill-based filtering nearly impossible across large applicant pools. Existing lightweight scripts often fail on multi-page PDFs, DOCX tables, partial skill name collisions (e.g., matching `C` inside `CSS` or `Java` inside `JavaScript`), or scanned image-only documents.

---

## 3. Objectives

- Extract raw text reliably from both PDF (`pdfplumber`) and DOCX (`python-docx`, including paragraphs and tables) resumes.
- Clean, normalize, and segment resume text into logical sections (`header`, `skills`, `education`, `experience`, `projects`, `certifications`).
- Extract candidate full name, email, phone number, categorized technical skills, education (degree, institution, level, graduation year), work experience, projects, certifications, and keywords using **spaCy NER** and validated pattern extractors.
- Persist structured, indexed candidate profiles in **PostgreSQL** via **SQLAlchemy ORM** and **Flask-Migrate**.
- Provide secure multi-user authentication (`Flask-Login`, password hashing, CSRF protection) so users can only access their own uploaded resumes.
- Deliver a responsive, Linear/Stripe-inspired recruitment dashboard with real-time **Chart.js** analytics and multi-filter PostgreSQL search.

---

## 4. Features

- **Public Landing & Project Pages:** Commercial SaaS landing page (`/`), project architecture overview (`/about`).
- **Secure Authentication:** Registration, login, logout, password hashing (`Werkzeug`), CSRF protection (`Flask-WTF`), duplicate email prevention, and account settings (`/settings`).
- **Drag-and-Drop Multi-File Upload:** Supports multiple PDF/DOCX uploads with progress bar, file type/size validation, SHA-256 duplicate prevention, corrupted file rejection, and clear OCR warning messages for scanned PDFs.
- **NLP Extraction Engine:** Modular Python extractors for names, contacts, phrase-aware categorized skills (Programming Languages, Web Technologies, Databases, Tools, AI/ML), education, experience, projects, and certifications.
- **Candidate Management:** View full candidate profiles, edit extracted fields and skills, download original resumes, preview raw extracted text, and delete records safely.
- **Advanced PostgreSQL Search:** Filter candidates by keyword, programming language, web technology, database, AI/ML skill, education level, graduation year, and sort order with pagination.
- **Live Analytics Dashboard:** Real database-driven KPIs and 4 Chart.js visualizations (Upload Activity, Top Technical Skills, Education Distribution, Skill Category Distribution).

---

## 5. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11+, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-Login, Flask-WTF |
| **NLP & Parsing** | spaCy (`en_core_web_sm`), Python `re`, `pdfplumber`, `python-docx` |
| **Database** | PostgreSQL, SQLAlchemy 2.0 ORM, `pg8000` / `psycopg` |
| **Frontend** | HTML5, CSS3, JavaScript, Bootstrap 5, Inter Font, Lucide Icons, Chart.js |
| **Testing** | `pytest`, Flask Test Client, `reportlab` (synthetic PDF generation) |

---

## 6. Application Architecture

```text
automated-resume-parser/
├── app/
│   ├── __init__.py                 # Flask app factory, error handlers, blueprint registration
│   ├── extensions.py               # SQLAlchemy, Migrate, LoginManager, CSRFProtect
│   ├── models.py                   # PostgreSQL ORM models & indexes
│   ├── routes/
│   │   ├── auth.py                 # Register, login, logout, settings
│   │   ├── dashboard.py            # Landing, about, dashboard overview
│   │   ├── resumes.py              # Multi-file upload, preview, download, re-parse, delete
│   │   ├── candidates.py           # Directory, profile details, edit, delete
│   │   ├── search.py               # Multi-filter database search & JSON API
│   │   └── analytics.py            # Analytics page & Chart.js JSON endpoints
│   ├── services/
│   │   ├── pdf_parser.py           # pdfplumber extractor + scanned PDF detection
│   │   ├── docx_parser.py          # python-docx paragraph + table extractor
│   │   ├── text_cleaner.py         # Unicode normalization & section segmentation
│   │   ├── nlp_processor.py        # spaCy NER & keyword extraction (+ resilient fallback)
│   │   ├── name_extractor.py       # NER + header + email-context name extractor
│   │   ├── contact_extractor.py    # Email & validated phone extractor
│   │   ├── skill_extractor.py      # Categorized phrase-aware skill matcher
│   │   ├── education_extractor.py  # Degree, institution, level, graduation year
│   │   ├── experience_extractor.py # Work experience, projects, certifications
│   │   └── resume_pipeline.py      # End-to-end extraction & DB transaction manager
│   ├── templates/                  # 13+ Jinja2 templates extending base.html
│   └── static/                     # Custom SaaS CSS & Chart.js/UI JavaScript
├── migrations/                     # Alembic database migrations
├── sample_resumes/                 # Fictional PDF & DOCX sample resumes
├── scripts/
│   └── generate_samples_and_seed.py
├── tests/                          # Automated pytest suite
├── uploads/                        # Local uploaded resume storage (gitignored)
├── config.py
├── run.py
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 7. NLP Workflow

```text
Resume Upload (PDF / DOCX)
        ↓
Validation (Extension, Size, Non-Empty, SHA-256 Duplicate Check)
        ↓
Document Text Extraction (pdfplumber / python-docx)
        ↓
Text Cleaning & Normalization (Unicode NFKC, bullet cleanup, whitespace)
        ↓
Section Segmentation (Header, Skills, Education, Experience, Projects, Certifications)
        ↓
spaCy NLP Processing (Tokenization, NER: PERSON / ORG / DATE, Keywords)
        ↓
Structured Extractors (Name, Email, Phone, Categorized Skills, Education, Experience)
        ↓
PostgreSQL Transaction Storage (Normalized tables + indexes)
        ↓
Searchable Candidate Dashboard & Chart.js Analytics
```

---

## 8. Database Schema

1. **`users`**: `id`, `name`, `email` (unique, indexed), `password_hash`, `created_at`
2. **`resumes`**: `id`, `user_id` (FK -> `users.id`), `original_filename`, `stored_filename` (unique), `file_path`, `file_size`, `file_type`, `file_hash`, `extracted_text`, `processing_status`, `processing_message`, `uploaded_at` — unique constraint `(user_id, file_hash)`
3. **`candidates`**: `id`, `resume_id` (FK -> `resumes.id`, unique), `full_name`, `email`, `phone`, `education`, `degree`, `college`, `education_level`, `experience`, `graduation_year`, `keywords`, `created_at`, `updated_at`
4. **`skills`**: `id`, `skill_name` (unique, indexed), `skill_category` (indexed)
5. **`candidate_skills`**: `id`, `candidate_id` (FK -> `candidates.id`), `skill_id` (FK -> `skills.id`) — unique constraint `(candidate_id, skill_id)`
6. **`projects`**: `id`, `candidate_id` (FK -> `candidates.id`), `project_title`, `project_description`
7. **`certifications`**: `id`, `candidate_id` (FK -> `candidates.id`), `certification_name`

---

## 9. Installation & PostgreSQL Configuration

### Step 1: Clone & Create Virtual Environment

```bash
git clone <your-repo-url>
cd automated-resume-parser
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

### Step 2: Install Dependencies & spaCy Model

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Step 3: PostgreSQL Setup

Create a PostgreSQL database and user (via `psql` or pgAdmin):

```sql
CREATE DATABASE resume_parser_db;
CREATE USER resume_user WITH PASSWORD 'your_strong_password';
GRANT ALL PRIVILEGES ON DATABASE resume_parser_db TO resume_user;
\c resume_parser_db
GRANT ALL ON SCHEMA public TO resume_user;
```

### Step 4: Configure Environment Variables

Copy `.env.example` to `.env` and update your credentials:

```bash
cp .env.example .env
```

Key variables in `.env`:

```env
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=replace-with-a-secure-random-secret-key
DATABASE_URL=postgresql+pg8000://resume_user:your_strong_password@localhost:5432/resume_parser_db
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=10485760
SPACY_MODEL=en_core_web_sm
```

### Step 5: Initialize Database Tables

```bash
flask db upgrade
```

*(Or if initializing tables directly via SQLAlchemy in a fresh environment: `python -c "from app import create_app; from app.extensions import db; app = create_app(); app.app_context().push(); db.create_all()"`)*

---

## 10. Running, Seeding & Website Login Steps

### Step 1: Seed Demo User & Sample Resumes

Generate the 5 fictional sample resumes and seed the demo account into your database:

```bash
python scripts/generate_samples_and_seed.py --seed
```

### Step 2: Start the Application Server

```bash
python run.py
```

Open `http://127.0.0.1:5000` in your browser.

### Step 3: Sign In to the Website

You can either **register a new account** at `http://127.0.0.1:5000/register` or sign in at `http://127.0.0.1:5000/login` using the seeded demo credentials (also displayed in the **Demo Login Credentials** card on the `/login` page when running in development mode):

| Field | Value |
| :--- | :--- |
| **Login URL** | `http://127.0.0.1:5000/login` |
| **Demo Email** | `demo@talentparse.local` |
| **Demo Password** | `DemoPass123!` |

1. Open `http://127.0.0.1:5000/login`.
2. Click **Use Demo Credentials** (or enter the email and password above manually).
3. Click **Sign In** to access the Dashboard, Upload Resumes, Candidate Directory, Search, and Analytics pages.

*(You can customize the demo credentials in `.env` using `DEMO_USER_EMAIL` and `DEMO_USER_PASSWORD`.)*

---

## 11. Running Automated Tests

Execute the `pytest` suite (uses an isolated temporary SQLite test database and temporary upload directory by default, or `TEST_DATABASE_URL` if provided):

```bash
pytest tests -v
```

---

## 12. Screenshots

Add screenshots of your running application here before final internship submission:

- `docs/screenshots/landing.png` — SaaS Landing Page
- `docs/screenshots/dashboard.png` — Analytics & KPI Dashboard
- `docs/screenshots/upload.png` — Drag-and-Drop Multi-File Upload
- `docs/screenshots/candidate_profile.png` — Extracted Candidate Profile
- `docs/screenshots/search.png` — PostgreSQL Multi-Filter Candidate Search

---

## 13. Limitations

- **Scanned / Image-Only PDFs:** PDFs without an embedded text layer cannot be parsed by `pdfplumber` and return a clear notice stating that OCR is not supported unless an optional OCR module (e.g., `pytesseract` + Tesseract OCR) is configured.
- **Unconventional Resume Layouts:** Heavily stylized multi-column graphics or custom icon-only headers may omit certain fields; unconfident fields are left `NULL` ("Unavailable") rather than fabricated.
- **Host Application Control:** On Windows systems with strict Smart App Control policies blocking unsigned native Cython `.pyd` extensions in `thinc`, `nlp_processor.py` automatically falls back to its pure-Python rule-based NER and keyword pipeline so the application remains fully operational.

---

## 14. Future Enhancements

- Optional OCR integration (`pytesseract` + `pdf2image`) for scanned PDFs.
- Job description matching & cosine-similarity candidate ranking.
- CSV / Excel candidate export and bulk recruiter notes.
- Background task queue (`Celery` / `RQ`) for large enterprise resume batches.
