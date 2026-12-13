from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.models import Candidate, CandidateSkill, Resume, Skill
from app.routes.resumes import _safe_remove_file
from app.services.skill_extractor import SKILL_DICTIONARY

candidates_bp = Blueprint("candidates", __name__)

_SKILL_TO_CATEGORY = {
    canonical.lower(): (canonical, category)
    for category, items in SKILL_DICTIONARY.items()
    for canonical in items
}


@candidates_bp.route("/candidates")
@login_required
def list_candidates():
    page = request.args.get("page", 1, type=int)
    q = (request.args.get("q") or "").strip()
    sort = (request.args.get("sort") or "newest").strip()

    query = (
        Candidate.query.join(Resume, Candidate.resume_id == Resume.id)
        .filter(Resume.user_id == current_user.id)
    )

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
                Candidate.candidate_skills.any(
                    CandidateSkill.skill.has(Skill.skill_name.ilike(like_term))
                ),
            )
        )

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

    pagination = db.paginate(query, page=page, per_page=10, error_out=False)
    return render_template(
        "candidates.html",
        candidates=pagination.items,
        pagination=pagination,
        filters={"q": q, "sort": sort},
    )


@candidates_bp.route("/candidates/<int:candidate_id>")
@login_required
def detail(candidate_id: int):
    candidate = (
        Candidate.query.join(Resume, Candidate.resume_id == Resume.id)
        .filter(Candidate.id == candidate_id, Resume.user_id == current_user.id)
        .first_or_404()
    )
    return render_template("candidate_details.html", candidate=candidate)


@candidates_bp.route("/candidates/<int:candidate_id>/edit", methods=["POST"])
@login_required
def edit(candidate_id: int):
    candidate = (
        Candidate.query.join(Resume, Candidate.resume_id == Resume.id)
        .filter(Candidate.id == candidate_id, Resume.user_id == current_user.id)
        .first_or_404()
    )

    def _opt(field_name: str) -> str | None:
        val = (request.form.get(field_name) or "").strip()
        return val if val else None

    candidate.full_name = _opt("full_name")
    candidate.email = _opt("email")
    candidate.phone = _opt("phone")
    candidate.degree = _opt("degree")
    candidate.college = _opt("college")
    candidate.education_level = _opt("education_level")
    candidate.education = _opt("education")
    candidate.experience = _opt("experience")
    candidate.keywords = _opt("keywords")

    grad_year_raw = (request.form.get("graduation_year") or "").strip()
    if grad_year_raw:
        if not grad_year_raw.isdigit() or not (1970 <= int(grad_year_raw) <= 2040):
            flash("Graduation year must be a valid 4-digit year between 1970 and 2040.", "danger")
            return redirect(url_for("candidates.detail", candidate_id=candidate.id)), 400
        candidate.graduation_year = int(grad_year_raw)
    else:
        candidate.graduation_year = None

    # Allow editing skills via comma-separated list
    if "skills_csv" in request.form:
        raw_skills = [
            s.strip()
            for s in (request.form.get("skills_csv") or "").split(",")
            if s.strip()
        ]
        candidate.candidate_skills.clear()
        db.session.flush()
        seen_ids: set[int] = set()
        for raw_name in raw_skills:
            canonical, category = _SKILL_TO_CATEGORY.get(
                raw_name.lower(), (raw_name[:100], "Other")
            )
            skill_obj = Skill.query.filter(
                Skill.skill_name.ilike(canonical)
            ).first()
            if not skill_obj:
                skill_obj = Skill(skill_name=canonical, skill_category=category)
                db.session.add(skill_obj)
                db.session.flush()
            if skill_obj.id not in seen_ids:
                seen_ids.add(skill_obj.id)
                db.session.add(
                    CandidateSkill(candidate_id=candidate.id, skill_id=skill_obj.id)
                )

    db.session.commit()
    flash("Candidate profile updated successfully.", "success")
    return redirect(url_for("candidates.detail", candidate_id=candidate.id))


@candidates_bp.route("/candidates/<int:candidate_id>/delete", methods=["POST"])
@login_required
def delete(candidate_id: int):
    candidate = (
        Candidate.query.join(Resume, Candidate.resume_id == Resume.id)
        .filter(Candidate.id == candidate_id, Resume.user_id == current_user.id)
        .first_or_404()
    )
    resume = candidate.resume
    name_label = candidate.full_name or resume.original_filename
    file_path = resume.file_path

    db.session.delete(resume)
    db.session.commit()
    _safe_remove_file(file_path)

    flash(f"Candidate '{name_label}' deleted successfully.", "success")
    return redirect(url_for("candidates.list_candidates"))
