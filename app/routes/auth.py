import re
from urllib.parse import urlparse
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors: list[str] = []
        if len(name) < 2 or len(name) > 120:
            errors.append("Full name must be between 2 and 120 characters.")
        if not EMAIL_REGEX.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if not errors and User.query.filter_by(email=email).first():
            errors.append("An account with this email address already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template("register.html", form_data={"name": name, "email": email}),
                400,
            )

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created successfully. Welcome to TalentParse AI!", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    demo_ctx = {
        "demo_email": current_app.config.get("DEMO_USER_EMAIL", ""),
        "demo_password": current_app.config.get("DEMO_USER_PASSWORD", ""),
    }

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = request.form.get("remember") == "on"

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html", email=email, **demo_ctx), 400

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash("Invalid email address or password.", "danger")
            return render_template("login.html", email=email, **demo_ctx), 401

        login_user(user, remember=remember)
        flash(f"Welcome back, {user.name}.", "success")

        next_page = request.args.get("next") or request.form.get("next")
        if next_page and urlparse(next_page).netloc == "" and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("dashboard.index"))

    return render_template("login.html", email="", **demo_ctx)


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "profile":
            name = (request.form.get("name") or "").strip()
            if len(name) < 2 or len(name) > 120:
                flash("Full name must be between 2 and 120 characters.", "danger")
                return render_template("settings.html"), 400
            current_user.name = name
            db.session.commit()
            flash("Profile details updated.", "success")
            return redirect(url_for("auth.settings"))

        if action == "password":
            current_pw = request.form.get("current_password") or ""
            new_pw = request.form.get("new_password") or ""
            confirm_pw = request.form.get("confirm_password") or ""

            if not current_user.check_password(current_pw):
                flash("Current password is incorrect.", "danger")
                return render_template("settings.html"), 400
            if len(new_pw) < 8:
                flash("New password must be at least 8 characters long.", "danger")
                return render_template("settings.html"), 400
            if new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
                return render_template("settings.html"), 400

            current_user.set_password(new_pw)
            db.session.commit()
            flash("Password updated successfully.", "success")
            return redirect(url_for("auth.settings"))

        flash("Unknown settings action.", "warning")
        return redirect(url_for("auth.settings"))

    resume_count = current_user.resumes.count()
    return render_template("settings.html", resume_count=resume_count)
