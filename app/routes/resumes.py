import hashlib
from pathlib import Path
import uuid
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Resume
from app.services.pdf_parser import DocumentParseError, ScannedPDFError
from app.services.resume_pipeline import process_resume_file

resumes_bp = Blueprint("resumes", __name__)


def _allowed_extension(filename: str) -> str | None:
    if "." not in filename:
        return None
    ext = filename.rsplit(".", 1)[1].lower().strip()
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"pdf", "docx"})
    return ext if ext in allowed else None


def _is_ajax_request() -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )


def _safe_remove_file(path_str: str) -> None:
    try:
        target = Path(path_str).resolve()
        upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
        if upload_root in target.parents and target.is_file():
            target.unlink(missing_ok=True)
    except OSError:
        pass


@resumes_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "GET":
        max_mb = round(current_app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024), 1)
        return render_template("upload.html", max_mb=max_mb)

    files = request.files.getlist("resumes")
    if not files or all((not f or not f.filename) for f in files):
        single = request.files.get("file")
        if single and single.filename:
            files = [single]

    valid_inputs = [f for f in files if f and f.filename]
    if not valid_inputs:
        msg = "Please select at least one PDF or DOCX resume file to upload."
        if _is_ajax_request():
            return jsonify({"error": msg, "results": []}), 400
        flash(msg, "danger")
        return redirect(url_for("resumes.upload")), 400

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = current_app.config["MAX_CONTENT_LENGTH"]

    results = []
    success_count = 0

    for file_storage in valid_inputs:
        original_name = Path(file_storage.filename).name
        ext = _allowed_extension(original_name)
        if not ext:
            results.append(
                {
                    "filename": original_name,
                    "status": "error",
                    "message": "Unsupported file type. Only PDF and DOCX resumes are accepted.",
                }
            )
            continue

        raw_bytes = file_storage.read()
        if not raw_bytes:
            results.append(
                {
                    "filename": original_name,
                    "status": "error",
                    "message": "The uploaded file is empty (0 bytes).",
                }
            )
            continue

        if len(raw_bytes) > max_bytes:
            limit_mb = round(max_bytes / (1024 * 1024), 1)
            results.append(
                {
                    "filename": original_name,
                    "status": "error",
                    "message": f"File exceeds maximum allowed size of {limit_mb} MB.",
                }
            )
            continue

        file_hash = hashlib.sha256(raw_bytes).hexdigest()
        duplicate = Resume.query.filter_by(
            user_id=current_user.id, file_hash=file_hash
        ).first()
        if duplicate:
            results.append(
                {
                    "filename": original_name,
                    "status": "duplicate",
                    "message": f"Duplicate upload: this resume matches '{duplicate.original_filename}' already in your workspace.",
                    "resume_id": duplicate.id,
                    "candidate_id": duplicate.candidate.id if duplicate.candidate else None,
                }
            )
            continue

        safe_base = secure_filename(original_name) or f"resume.{ext}"
        stored_name = f"{uuid.uuid4().hex}_{safe_base}"
        dest_path = upload_dir / stored_name
        dest_path.write_bytes(raw_bytes)

        resume = Resume(
            user_id=current_user.id,
            original_filename=original_name[:255],
            stored_filename=stored_name[:255],
            file_path=str(dest_path),
            file_size=len(raw_bytes),
            file_type=ext,
            file_hash=file_hash,
            processing_status="pending",
        )
        db.session.add(resume)
        db.session.commit()

        try:
            candidate = process_resume_file(resume)
            success_count += 1
            results.append(
                {
                    "filename": original_name,
                    "status": "success",
                    "message": f"Parsed candidate '{candidate.full_name or 'Name Unavailable'}' ({len(candidate.skills)} skills extracted).",
                    "resume_id": resume.id,
                    "candidate_id": candidate.id,
                    "candidate_name": candidate.full_name,
                    "skills_count": len(candidate.skills),
                }
            )
        except ScannedPDFError as exc:
            # Remove resume record & file so user can retry or avoid clutter
            db.session.delete(resume)
            db.session.commit()
            _safe_remove_file(str(dest_path))
            results.append(
                {
                    "filename": original_name,
                    "status": "ocr_required",
                    "message": str(exc),
                }
            )
        except DocumentParseError as exc:
            db.session.delete(resume)
            db.session.commit()
            _safe_remove_file(str(dest_path))
            results.append(
                {
                    "filename": original_name,
                    "status": "error",
                    "message": str(exc),
                }
            )
        except Exception:
            db.session.rollback()
            try:
                db.session.delete(resume)
                db.session.commit()
            except Exception:
                db.session.rollback()
            _safe_remove_file(str(dest_path))
            results.append(
                {
                    "filename": original_name,
                    "status": "error",
                    "message": "Unexpected error while parsing the resume.",
                }
            )

    if _is_ajax_request():
        status_code = 200 if success_count > 0 else 400
        return (
            jsonify(
                {
                    "success_count": success_count,
                    "total_count": len(results),
                    "results": results,
                }
            ),
            status_code,
        )

    for item in results:
        cat = "success" if item["status"] == "success" else (
            "warning" if item["status"] in {"duplicate", "ocr_required"} else "danger"
        )
        flash(f"{item['filename']}: {item['message']}", cat)

    if success_count > 0:
        return redirect(url_for("resumes.list_resumes"))
    return redirect(url_for("resumes.upload")), 400


@resumes_bp.route("/resumes")
@login_required
def list_resumes():
    page = request.args.get("page", 1, type=int)
    file_type = (request.args.get("type") or "").strip().lower()
    q = (request.args.get("q") or "").strip()

    query = Resume.query.filter_by(user_id=current_user.id)
    if file_type in {"pdf", "docx"}:
        query = query.filter(Resume.file_type == file_type)
    if q:
        query = query.filter(Resume.original_filename.ilike(f"%{q}%"))

    pagination = db.paginate(
        query.order_by(Resume.uploaded_at.desc()),
        page=page,
        per_page=10,
        error_out=False,
    )
    return render_template(
        "resumes.html",
        resumes=pagination.items,
        pagination=pagination,
        filters={"type": file_type, "q": q},
    )


@resumes_bp.route("/resumes/<int:resume_id>/preview")
@login_required
def preview_resume(resume_id: int):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    return jsonify(
        {
            "id": resume.id,
            "original_filename": resume.original_filename,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "processing_status": resume.processing_status,
            "processing_message": resume.processing_message,
            "uploaded_at": resume.uploaded_at.strftime("%b %d, %Y %H:%M UTC"),
            "extracted_text": resume.extracted_text or "No extracted text available.",
            "candidate_id": resume.candidate.id if resume.candidate else None,
        }
    )


@resumes_bp.route("/resumes/<int:resume_id>/download")
@login_required
def download_resume(resume_id: int):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    file_path = Path(resume.file_path).resolve()
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    if upload_root not in file_path.parents or not file_path.is_file():
        abort(404)

    return send_file(
        file_path,
        as_attachment=True,
        download_name=resume.original_filename,
    )


@resumes_bp.route("/resumes/<int:resume_id>/reparse", methods=["POST"])
@login_required
def reparse_resume(resume_id: int):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    try:
        candidate = process_resume_file(resume)
        flash(
            f"Re-parsed '{resume.original_filename}' successfully ({len(candidate.skills)} skills detected).",
            "success",
        )
    except DocumentParseError as exc:
        flash(f"Could not re-parse '{resume.original_filename}': {exc}", "danger")
    return redirect(url_for("resumes.list_resumes"))


@resumes_bp.route("/resumes/<int:resume_id>/delete", methods=["POST"])
@login_required
def delete_resume(resume_id: int):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    filename = resume.original_filename
    file_path = resume.file_path

    db.session.delete(resume)
    db.session.commit()
    _safe_remove_file(file_path)

    flash(f"Deleted resume '{filename}' and its associated candidate profile.", "success")
    next_target = request.form.get("next")
    if next_target == "candidates":
        return redirect(url_for("candidates.list_candidates"))
    return redirect(url_for("resumes.list_resumes"))
