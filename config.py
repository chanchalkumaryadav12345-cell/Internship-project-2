import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get_or_create_dev_secret() -> str:
    """Return SECRET_KEY from environment or persist a local dev-only random key."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key

    # Avoid hardcoded secret keys in source; generate a local ephemeral key for dev.
    secret_file = BASE_DIR / "instance" / ".dev_secret"
    secret_file.parent.mkdir(parents=True, exist_ok=True)
    if secret_file.exists():
        return secret_file.read_text(encoding="utf-8").strip()

    generated = secrets.token_hex(32)
    secret_file.write_text(generated, encoding="utf-8")
    return generated


class Config:
    """Base application configuration."""

    SECRET_KEY = _get_or_create_dev_secret()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql+pg8000://postgres:postgres@localhost:5432/resume_parser_db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    UPLOAD_FOLDER = str(
        Path(os.environ.get("UPLOAD_FOLDER", BASE_DIR / "uploads")).resolve()
    )
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {"pdf", "docx"}

    SPACY_MODEL = os.environ.get("SPACY_MODEL", "en_core_web_sm")

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    DEMO_USER_EMAIL = os.environ.get("DEMO_USER_EMAIL", "")
    DEMO_USER_PASSWORD = os.environ.get("DEMO_USER_PASSWORD", "")


class DevelopmentConfig(Config):
    """Development configuration."""

    DEBUG = True
    DEMO_USER_EMAIL = os.environ.get("DEMO_USER_EMAIL", "demo@talentparse.local")
    DEMO_USER_PASSWORD = os.environ.get("DEMO_USER_PASSWORD", "DemoPass123!")


class ProductionConfig(Config):
    """Production configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"


class TestingConfig(Config):
    """Isolated configuration for automated pytest execution."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'instance' / 'test_suite.db').as_posix()}",
    )
    SQLALCHEMY_ENGINE_OPTIONS = {}


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
