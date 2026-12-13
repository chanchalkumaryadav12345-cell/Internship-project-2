from pathlib import Path
from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from config import config_by_name
from app.extensions import csrf, db, login_manager, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for the Automated Resume Parser web application."""
    app = Flask(__name__, instance_relative_config=True)

    selected_config = config_name or "default"
    app.config.from_object(config_by_name[selected_config])

    # Ensure upload and instance directories exist
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    # Initialize Flask extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models so Flask-Migrate / SQLAlchemy metadata sees all tables
    from app import models  # noqa: F401

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.resumes import resumes_bp
    from app.routes.candidates import candidates_bp
    from app.routes.search import search_bp
    from app.routes.analytics import analytics_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(resumes_bp)
    app.register_blueprint(candidates_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(analytics_bp)

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        if request.accept_mimetypes.best == "application/json" or request.is_json:
            return jsonify({"error": "Security token expired or invalid. Please refresh and try again."}), 400
        return render_template("error.html", code=400, title="Security Check Failed", message=error.description), 400

    @app.errorhandler(404)
    def handle_404(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return render_template("error.html", code=404, title="Page Not Found", message="The page or record you requested could not be found."), 404

    @app.errorhandler(413)
    def handle_413(_error):
        limit_mb = round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024), 1)
        msg = f"Uploaded file exceeds the maximum allowed size of {limit_mb} MB."
        if request.accept_mimetypes.best == "application/json" or request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"error": msg}), 413
        return render_template("error.html", code=413, title="File Too Large", message=msg), 413

    @app.errorhandler(500)
    def handle_500(_error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected internal error occurred."}), 500
        return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred while processing your request."), 500

    return app
