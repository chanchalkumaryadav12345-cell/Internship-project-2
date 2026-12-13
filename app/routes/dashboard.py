from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from app.extensions import db
from app.models import Candidate, CandidateSkill, Resume, Skill
from app.services.nlp_processor import load_spacy_model

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def landing():
    return render_template("landing.html")


@dashboard_bp.route("/about")
def about():
    _, nlp_note = load_spacy_model()
    return render_template("about.html", nlp_engine_note=nlp_note)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    user_id = current_user.id

    total_resumes = (
        db.session.query(func.count(Resume.id))
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )

    total_candidates = (
        db.session.query(func.count(Candidate.id))
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )

    total_skills = (
        db.session.query(func.count(CandidateSkill.id))
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )

    distinct_skills = (
        db.session.query(func.count(func.distinct(Skill.id)))
        .join(CandidateSkill, Skill.id == CandidateSkill.skill_id)
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )

    total_education = (
        db.session.query(func.count(Candidate.id))
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(
            Resume.user_id == user_id,
            or_(
                Candidate.education.isnot(None),
                Candidate.degree.isnot(None),
                Candidate.college.isnot(None),
            ),
        )
        .scalar()
        or 0
    )

    recent_uploads = (
        Resume.query.filter_by(user_id=user_id)
        .order_by(Resume.uploaded_at.desc())
        .limit(6)
        .all()
    )

    top_skills = (
        db.session.query(Skill.skill_name, Skill.skill_category, func.count(CandidateSkill.id).label("cnt"))
        .join(CandidateSkill, Skill.id == CandidateSkill.skill_id)
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .group_by(Skill.id, Skill.skill_name, Skill.skill_category)
        .order_by(func.count(CandidateSkill.id).desc(), Skill.skill_name.asc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        stats={
            "total_resumes": total_resumes,
            "total_candidates": total_candidates,
            "total_skills": total_skills,
            "distinct_skills": distinct_skills,
            "total_education": total_education,
        },
        recent_uploads=recent_uploads,
        top_skills=top_skills,
    )
