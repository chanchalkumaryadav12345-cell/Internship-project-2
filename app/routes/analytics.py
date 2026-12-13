from collections import Counter
from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.models import Candidate, CandidateSkill, Certification, Project, Resume, Skill

analytics_bp = Blueprint("analytics", __name__)


def _compute_analytics_payload(user_id: int) -> dict:
    # 1. Resume upload activity grouped by date
    resumes = (
        Resume.query.filter_by(user_id=user_id)
        .order_by(Resume.uploaded_at.asc())
        .all()
    )
    date_counts: Counter[str] = Counter()
    for res in resumes:
        if res.uploaded_at:
            date_counts[res.uploaded_at.strftime("%Y-%m-%d")] += 1

    upload_labels = list(date_counts.keys())
    upload_values = list(date_counts.values())

    # 2. Top 10 most common technical skills
    top_skill_rows = (
        db.session.query(Skill.skill_name, func.count(CandidateSkill.id).label("cnt"))
        .join(CandidateSkill, Skill.id == CandidateSkill.skill_id)
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .group_by(Skill.id, Skill.skill_name)
        .order_by(func.count(CandidateSkill.id).desc(), Skill.skill_name.asc())
        .limit(10)
        .all()
    )

    # 3. Education distribution
    edu_rows = (
        db.session.query(
            func.coalesce(Candidate.education_level, "Unspecified").label("lvl"),
            func.count(Candidate.id).label("cnt"),
        )
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .group_by(func.coalesce(Candidate.education_level, "Unspecified"))
        .order_by(func.count(Candidate.id).desc())
        .all()
    )

    # 4. Skill category distribution
    cat_rows = (
        db.session.query(Skill.skill_category, func.count(CandidateSkill.id).label("cnt"))
        .join(CandidateSkill, Skill.id == CandidateSkill.skill_id)
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .group_by(Skill.skill_category)
        .order_by(func.count(CandidateSkill.id).desc())
        .all()
    )

    return {
        "upload_activity": {
            "labels": upload_labels,
            "values": upload_values,
        },
        "top_skills": {
            "labels": [r[0] for r in top_skill_rows],
            "values": [r[1] for r in top_skill_rows],
        },
        "education_distribution": {
            "labels": [r[0] for r in edu_rows],
            "values": [r[1] for r in edu_rows],
        },
        "skill_categories": {
            "labels": [r[0] for r in cat_rows],
            "values": [r[1] for r in cat_rows],
        },
    }


@analytics_bp.route("/analytics")
@login_required
def index():
    user_id = current_user.id

    total_candidates = (
        db.session.query(func.count(Candidate.id))
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )
    total_projects = (
        db.session.query(func.count(Project.id))
        .join(Candidate, Project.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )
    total_certifications = (
        db.session.query(func.count(Certification.id))
        .join(Candidate, Certification.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )
    total_skill_mentions = (
        db.session.query(func.count(CandidateSkill.id))
        .join(Candidate, CandidateSkill.candidate_id == Candidate.id)
        .join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
        .scalar()
        or 0
    )

    charts = _compute_analytics_payload(user_id)
    return render_template(
        "analytics.html",
        summary={
            "total_candidates": total_candidates,
            "total_projects": total_projects,
            "total_certifications": total_certifications,
            "total_skill_mentions": total_skill_mentions,
        },
        charts=charts,
    )


@analytics_bp.route("/api/analytics/charts")
@login_required
def chart_data():
    return jsonify(_compute_analytics_payload(current_user.id))
