from dataclasses import dataclass, field
from pathlib import Path

from app.extensions import db
from app.models import (
    Candidate,
    CandidateSkill,
    Certification,
    Project,
    Resume,
    Skill,
)
from app.services.contact_extractor import extract_email, extract_phone
from app.services.docx_parser import extract_text_from_docx
from app.services.education_extractor import EducationInfo, extract_education
from app.services.experience_extractor import (
    ExtractedProject,
    extract_certifications,
    extract_experience,
    extract_projects,
)
from app.services.name_extractor import extract_name
from app.services.nlp_processor import NLPAnalysisResult, analyze_text
from app.services.pdf_parser import (
    DocumentParseError,
    ScannedPDFError,
    extract_text_from_pdf,
)
from app.services.skill_extractor import ExtractedSkill, extract_skills
from app.services.text_cleaner import clean_text, split_sections


@dataclass
class ParsedResumeData:
    """Complete structured output from the NLP resume parsing pipeline."""

    cleaned_text: str
    full_name: str | None
    email: str | None
    phone: str | None
    education_info: EducationInfo
    experience: str | None
    skills: list[ExtractedSkill] = field(default_factory=list)
    projects: list[ExtractedProject] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    nlp_engine_note: str = ""


def extract_raw_document(file_path: str | Path, file_type: str) -> str:
    """Extract raw text from a PDF or DOCX resume file."""
    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        return extract_text_from_pdf(file_path).text
    if ext == "docx":
        return extract_text_from_docx(file_path).text
    raise DocumentParseError(f"Unsupported file format: .{ext}")


def parse_resume_text(raw_text: str) -> ParsedResumeData:
    """Run cleaning, NLP analysis, and structured information extraction on raw text."""
    cleaned = clean_text(raw_text)
    sections = split_sections(cleaned)
    nlp_result: NLPAnalysisResult = analyze_text(cleaned)

    email = extract_email(cleaned)
    phone = extract_phone(cleaned)
    full_name = extract_name(cleaned, nlp_result=nlp_result, email=email)
    skills = extract_skills(cleaned)
    edu_info = extract_education(cleaned, sections=sections, nlp_result=nlp_result)
    experience = extract_experience(cleaned, sections=sections, nlp_result=nlp_result)
    projects = extract_projects(cleaned, sections=sections)
    certifications = extract_certifications(cleaned, sections=sections)

    return ParsedResumeData(
        cleaned_text=cleaned,
        full_name=full_name,
        email=email,
        phone=phone,
        education_info=edu_info,
        experience=experience,
        skills=skills,
        projects=projects,
        certifications=certifications,
        keywords=nlp_result.keywords,
        nlp_engine_note=nlp_result.engine_note,
    )


def get_or_create_skill(skill_name: str, skill_category: str) -> Skill:
    """Fetch existing normalized skill or insert a new one."""
    existing = Skill.query.filter_by(skill_name=skill_name).first()
    if existing:
        return existing
    skill = Skill(skill_name=skill_name, skill_category=skill_category)
    db.session.add(skill)
    db.session.flush()
    return skill


def save_parsed_candidate(resume: Resume, parsed: ParsedResumeData) -> Candidate:
    """Persist or update the parsed Candidate and normalized relations for a Resume."""
    resume.extracted_text = parsed.cleaned_text
    resume.processing_status = "processed"
    resume.processing_message = f"Parsed successfully using {parsed.nlp_engine_note}."

    candidate = resume.candidate
    if candidate is None:
        candidate = Candidate(resume=resume)
        db.session.add(candidate)

    candidate.full_name = parsed.full_name
    candidate.email = parsed.email
    candidate.phone = parsed.phone
    candidate.education = parsed.education_info.education
    candidate.degree = parsed.education_info.degree
    candidate.college = parsed.education_info.college
    candidate.education_level = parsed.education_info.education_level
    candidate.graduation_year = parsed.education_info.graduation_year
    candidate.experience = parsed.experience
    candidate.keywords = ", ".join(parsed.keywords) if parsed.keywords else None

    db.session.flush()

    # Replace child relations cleanly when re-parsing or creating
    candidate.candidate_skills.clear()
    candidate.projects.clear()
    candidate.certifications.clear()
    db.session.flush()

    seen_skill_ids: set[int] = set()
    for sk in parsed.skills:
        skill_obj = get_or_create_skill(sk.name, sk.category)
        if skill_obj.id not in seen_skill_ids:
            seen_skill_ids.add(skill_obj.id)
            db.session.add(
                CandidateSkill(candidate_id=candidate.id, skill_id=skill_obj.id)
            )

    for proj in parsed.projects:
        db.session.add(
            Project(
                candidate_id=candidate.id,
                project_title=proj.title,
                project_description=proj.description,
            )
        )

    for cert_name in parsed.certifications:
        db.session.add(
            Certification(
                candidate_id=candidate.id,
                certification_name=cert_name,
            )
        )

    return candidate


def process_resume_file(resume: Resume) -> Candidate:
    """Execute full document extraction -> NLP parsing -> DB persistence for a Resume."""
    try:
        raw_text = extract_raw_document(resume.file_path, resume.file_type)
        parsed = parse_resume_text(raw_text)
        candidate = save_parsed_candidate(resume, parsed)
        db.session.commit()
        return candidate
    except ScannedPDFError as exc:
        db.session.rollback()
        resume.processing_status = "ocr_required"
        resume.processing_message = str(exc)
        db.session.commit()
        raise
    except DocumentParseError as exc:
        db.session.rollback()
        resume.processing_status = "failed"
        resume.processing_message = str(exc)
        db.session.commit()
        raise
    except Exception:
        db.session.rollback()
        raise
