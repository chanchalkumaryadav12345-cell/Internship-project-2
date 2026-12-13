from app.models import User


def test_register_and_login_flow(client, app):
    resp = client.post(
        "/register",
        data={
            "name": "Asha Patel",
            "email": "asha@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Talent Workspace Overview" in resp.data

    with app.app_context():
        user = User.query.filter_by(email="asha@example.com").first()
        assert user is not None
        assert user.password_hash != "Password123!"
        assert user.check_password("Password123!")

    # Logout and re-login
    logout_resp = client.post("/logout", follow_redirects=True)
    assert logout_resp.status_code == 200
    assert b"Sign in to your workspace" in logout_resp.data

    login_resp = client.post(
        "/login",
        data={"email": "asha@example.com", "password": "Password123!"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Welcome back, Asha Patel" in login_resp.data


def test_duplicate_email_prevention(client, create_user):
    create_user("Existing User", "dup@example.com", "Password123!")
    resp = client.post(
        "/register",
        data={
            "name": "Another Person",
            "email": "DUP@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert resp.status_code == 400
    assert b"already exists" in resp.data


def test_invalid_login_rejected(client, create_user):
    create_user("Valid User", "valid@example.com", "Password123!")
    resp = client.post(
        "/login",
        data={"email": "valid@example.com", "password": "WrongPassword"},
    )
    assert resp.status_code == 401
    assert b"Invalid email address or password" in resp.data


def test_protected_routes_require_authentication(client):
    for route in ["/dashboard", "/upload", "/resumes", "/candidates", "/search", "/analytics", "/settings"]:
        resp = client.get(route)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


def test_settings_profile_and_password_update(client, create_user, app):
    create_user("Original Name", "settings@example.com", "OldPass123!")
    client.post("/login", data={"email": "settings@example.com", "password": "OldPass123!"})

    resp = client.post(
        "/settings",
        data={"action": "profile", "name": "Updated Name"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Profile details updated" in resp.data

    pw_resp = client.post(
        "/settings",
        data={
            "action": "password",
            "current_password": "OldPass123!",
            "new_password": "NewPass456!",
            "confirm_password": "NewPass456!",
        },
        follow_redirects=True,
    )
    assert pw_resp.status_code == 200
    assert b"Password updated successfully" in pw_resp.data

    with app.app_context():
        user = User.query.filter_by(email="settings@example.com").first()
        assert user.name == "Updated Name"
        assert user.check_password("NewPass456!")
