from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.models import Candidate, CandidateSkill, Resume, Skill
from app.services.skill_extractor import SKILL_DICTIONARY

search_bp = Blueprint("search", __name__)


def _build_search_query(user_id: int, params: dict):
    query = (
        Candidate.query.join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == user_id)
    )

    q = (params.get("q") or "").strip()
    if q:
        like_term = f"%{q}%"
        query = query.filter(
            or_(
                Candidate.full_name.ilike(like_term),
                Candidate.email.ilike(like_term),
                Candidate.degree.ilike(like_term),
                Candidate.college.ilike(like_term),
                Candidate.education.ilike(like_term),
                Candidate.experience.ilike(like_term),
                Candidate.keywords.ilike(like_term),
                Candidate.candidate_skills.any(
                    CandidateSkill.skill.has(Skill.skill_name.ilike(like_term))
                ),
            )
        )

    skill_filter_map = {
        "prog_lang": "Programming Languages",
        "web_tech": "Web Technologies",
        "database": "Databases",
        "ai_ml": "AI / ML",
        "tool": "Tools",
    }

    for param_name, category_name in skill_filter_map.items():
        skill_val = (params.get(param_name) or "").strip()
        if skill_val:
            query = query.filter(
                Candidate.candidate_skills.any(
                    CandidateSkill.skill.has(
                        db.and_(
                            Skill.skill_name.ilike(skill_val),
                            Skill.skill_category == category_name,
                        )
                    )
                )
            )

    education_level = (params.get("education_level") or "").strip()
    if education_level:
        query = query.filter(Candidate.education_level == education_level)

    grad_year_raw = (params.get("graduation_year") or "").strip()
    if grad_year_raw.isdigit():
        query = query.filter(Candidate.graduation_year == int(grad_year_raw))

    sort = (params.get("sort") or "newest").strip()
    if sort == "oldest":
        query = query.order_by(Candidate.created_at.asc())
    elif sort == "name_asc":
        query = query.order_by(Candidate.full_name.asc().nullslast())
    elif sort == "name_desc":
        query = query.order_by(Candidate.full_name.desc().nullslast())
    elif sort == "grad_desc":
        query = query.order_by(Candidate.graduation_year.desc().nullslast())
    else:
        query = query.order_by(Candidate.created_at.desc())

    return query


@search_bp.route("/search")
@login_required
def search_candidates():
    page = request.args.get("page", 1, type=int)
    params = {
        "q": request.args.get("q", ""),
        "prog_lang": request.args.get("prog_lang", ""),
        "web_tech": request.args.get("web_tech", ""),
        "database": request.args.get("database", ""),
        "ai_ml": request.args.get("ai_ml", ""),
        "tool": request.args.get("tool", ""),
        "education_level": request.args.get("education_level", ""),
        "graduation_year": request.args.get("graduation_year", ""),
        "sort": request.args.get("sort", "newest"),
    }

    query = _build_search_query(current_user.id, params)
    pagination = db.paginate(query, page=page, per_page=10, error_out=False)

    # Available graduation years from user's database records
    grad_years = [
        row[0]
        for row in (
            db.session.query(Candidate.graduation_year)
            .join(Resume, Candidate.resume_id == Resume.id)
            .filter(
                Resume.user_id == current_user.id,
                Candidate.graduation_year.isnot(None),
            )
            .distinct()
            .order_by(Candidate.graduation_year.desc())
            .all()
        )
    ]

    filter_options = {
        "prog_langs": sorted(SKILL_DICTIONARY["Programming Languages"].keys()),
        "web_techs": sorted(SKILL_DICTIONARY["Web Technologies"].keys()),
        "databases": sorted(SKILL_DICTIONARY["Databases"].keys()),
        "ai_ml_skills": sorted(SKILL_DICTIONARY["AI / ML"].keys()),
        "tools": sorted(SKILL_DICTIONARY["Tools"].keys()),
        "education_levels": ["Bachelor's", "Master's", "Doctorate", "Diploma"],
        "graduation_years": grad_years,
    }

    return render_template(
        "search.html",
        candidates=pagination.items,
        pagination=pagination,
        filters=params,
        filter_options=filter_options,
    )


@search_bp.route("/api/search")
@login_required
def api_search():
    page = request.args.get("page", 1, type=int)
    query = _build_search_query(current_user.id, request.args)
    pagination = db.paginate(query, page=page, per_page=10, error_out=False)

    return jsonify(
        {
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
            "candidates": [
                {
                    "id": c.id,
                    "full_name": c.full_name,
                    "email": c.email,
                    "phone": c.phone,
                    "degree": c.degree,
                    "college": c.college,
                    "education_level": c.education_level,
                    "graduation_year": c.graduation_year,
                    "skills": [s.skill_name for s in c.skills],
                }
                for c in pagination.items
            ],
        }
    )
