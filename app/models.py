from datetime import datetime, timezone
from flask_login import UserMixin
from sqlalchemy import Index, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


def utcnow() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    """Registered user account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    resumes = db.relationship(
        "Resume",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.email}>"


@login_manager.user_loader
def load_user(user_id: str):
    if not user_id or not str(user_id).isdigit():
        return None
    return db.session.get(User, int(user_id))


class Resume(db.Model):
    """Uploaded resume document metadata and raw extracted text."""

    __tablename__ = "resumes"
    __table_args__ = (
        UniqueConstraint("user_id", "file_hash", name="uq_user_resume_hash"),
        Index("ix_resumes_user_uploaded", "user_id", "uploaded_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_path = db.Column(db.String(512), nullable=False)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    file_type = db.Column(db.String(16), nullable=False)
    file_hash = db.Column(db.String(64), nullable=False, index=True)
    extracted_text = db.Column(db.Text, nullable=True)
    processing_status = db.Column(
        db.String(32), nullable=False, default="pending", index=True
    )
    processing_message = db.Column(db.String(512), nullable=True)
    uploaded_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    user = db.relationship("User", back_populates="resumes")
    candidate = db.relationship(
        "Candidate",
        back_populates="resume",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Resume {self.original_filename} ({self.processing_status})>"


class Candidate(db.Model):
    """Structured candidate profile parsed from an uploaded resume."""

    __tablename__ = "candidates"
    __table_args__ = (
        Index("ix_candidates_name_email", "full_name", "email"),
        Index("ix_candidates_edu_year", "education_level", "graduation_year"),
    )

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(
        db.Integer,
        db.ForeignKey("resumes.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    full_name = db.Column(db.String(180), nullable=True, index=True)
    email = db.Column(db.String(255), nullable=True, index=True)
    phone = db.Column(db.String(40), nullable=True)
    education = db.Column(db.Text, nullable=True)
    degree = db.Column(db.String(180), nullable=True, index=True)
    college = db.Column(db.String(255), nullable=True, index=True)
    education_level = db.Column(db.String(64), nullable=True, index=True)
    experience = db.Column(db.Text, nullable=True)
    graduation_year = db.Column(db.Integer, nullable=True, index=True)
    keywords = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    resume = db.relationship("Resume", back_populates="candidate")
    candidate_skills = db.relationship(
        "CandidateSkill",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    projects = db.relationship(
        "Project",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    certifications = db.relationship(
        "Certification",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    @property
    def skills(self):
        return [cs.skill for cs in self.candidate_skills if cs.skill is not None]

    @property
    def skills_by_category(self):
        grouped = {}
        for cs in self.candidate_skills:
            if cs.skill:
                grouped.setdefault(cs.skill.skill_category, []).append(cs.skill.skill_name)
        return grouped

    @property
    def keyword_list(self):
        if not self.keywords:
            return []
        return [kw.strip() for kw in self.keywords.split(",") if kw.strip()]

    def __repr__(self) -> str:
        return f"<Candidate {self.full_name or 'Unknown'}>"


class Skill(db.Model):
    """Normalized catalog of technical skills and their categories."""

    __tablename__ = "skills"
    __table_args__ = (
        Index("ix_skills_category_name", "skill_category", "skill_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    skill_name = db.Column(db.String(100), nullable=False, unique=True, index=True)
    skill_category = db.Column(db.String(100), nullable=False, index=True)

    candidate_skills = db.relationship(
        "CandidateSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Skill {self.skill_name} ({self.skill_category})>"


class CandidateSkill(db.Model):
    """Association table linking candidates to extracted skills."""

    __tablename__ = "candidate_skills"
    __table_args__ = (
        UniqueConstraint("candidate_id", "skill_id", name="uq_candidate_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(
        db.Integer,
        db.ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    candidate = db.relationship("Candidate", back_populates="candidate_skills")
    skill = db.relationship("Skill", back_populates="candidate_skills")


class Project(db.Model):
    """Extracted candidate project entry."""

    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(
        db.Integer,
        db.ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_title = db.Column(db.String(255), nullable=False)
    project_description = db.Column(db.Text, nullable=True)

    candidate = db.relationship("Candidate", back_populates="projects")


class Certification(db.Model):
    """Extracted candidate certification entry."""

    __tablename__ = "certifications"

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(
        db.Integer,
        db.ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    certification_name = db.Column(db.String(255), nullable=False)

    candidate = db.relationship("Candidate", back_populates="certifications")
