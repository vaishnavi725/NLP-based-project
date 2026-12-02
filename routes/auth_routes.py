"""Authentication routes and Flask-Login user loader."""

import sqlite3

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_bcrypt import Bcrypt
from flask_login import UserMixin, current_user, login_required, login_user, logout_user

from database.db_connection import count_admins, fetch_admin_by_id, fetch_admin_by_username

auth_bp = Blueprint("auth", __name__)
bcrypt = Bcrypt()


class AdminUser(UserMixin):
    """Flask-Login user model backed by the SQLite Admin table."""

    def __init__(self, admin_id: int, username: str) -> None:
        self.id = str(admin_id)
        self.admin_id = admin_id
        self.username = username


def load_admin_user(user_id: str) -> AdminUser | None:
    """Reload an AdminUser from SQLite by session user_id."""
    try:
        numeric_id = int(user_id)
    except (TypeError, ValueError):
        return None

    try:
        record = fetch_admin_by_id(numeric_id)
    except sqlite3.Error:
        return None

    if not record:
        return None
    return AdminUser(admin_id=record["admin_id"], username=record["username"])


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render login page and authenticate admin credentials."""
    if request.method == "GET":
        if current_user.is_authenticated:
            return redirect(url_for("admin.dashboard"))
        has_admin = True
        try:
            has_admin = count_admins() > 0
        except sqlite3.Error:
            has_admin = True
        return render_template("login.html", has_admin=has_admin)

    is_json = request.is_json
    data = request.get_json(silent=True) if is_json else request.form
    username = (data.get("username") or "").strip() if data else ""
    password = (data.get("password") or "") if data else ""

    if not username or not password:
        msg = "Username and password are required."
        if is_json:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "danger")
        return render_template("login.html", has_admin=True), 400

    try:
        admin_record = fetch_admin_by_username(username)
    except sqlite3.Error:
        current_app.logger.exception("Database error during admin login.")
        msg = "Database connection unavailable. Please try again later."
        if is_json:
            return jsonify({"success": False, "error": msg}), 503
        flash(msg, "danger")
        return render_template("login.html", has_admin=True), 503

    if not admin_record or not bcrypt.check_password_hash(
        admin_record["password_hash"], password
    ):
        msg = "Invalid username or password."
        if is_json:
            return jsonify({"success": False, "error": msg}), 401
        flash(msg, "danger")
        return render_template("login.html", has_admin=True), 401

    user = AdminUser(
        admin_id=admin_record["admin_id"], username=admin_record["username"]
    )
    login_user(user)

    if is_json:
        return jsonify(
            {
                "success": True,
                "message": "Login successful.",
                "username": user.username,
            }
        )

    next_url = request.args.get("next")
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect(url_for("admin.dashboard"))


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    """Log out the current admin user."""
    logout_user()
    if request.is_json:
        return jsonify({"success": True, "message": "Logged out successfully."})
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
