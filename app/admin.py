import hmac
import secrets
import sqlite3

from flask import Blueprint, abort, redirect, render_template, request, session
from werkzeug.security import generate_password_hash

from .db import get_db

bp = Blueprint("admin", __name__)


def csrf_token():
    token = session.get("csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def require_admin():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    user = get_db().execute(
        "SELECT role, active, session_version FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return None

    if user["role"] != "admin":
        abort(403)

    return user


@bp.route("/admin/users", methods=["GET", "POST"])
def users_page():
    if require_admin() is None:
        return redirect("/login")

    token = csrf_token()
    error = None

    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent_token, session.get("csrf_token", "")):
            abort(403)

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "")
        password = request.form.get("temporary_password", "")

        if not name or not email:
            error = "Name and email are required."
        elif role not in ("student", "staff"):
            error = "Choose Student or Staff."
        elif not 12 <= len(password) <= 128:
            error = "Temporary password must be 12 to 128 characters."
        else:
            try:
                get_db().execute(
                    """
                    INSERT INTO users
                        (name, email, password_hash, role, active,
                         must_change_password, created_at)
                    VALUES (?, ?, ?, ?, 1, 1,
                            strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                    """,
                    (name, email, generate_password_hash(password), role),
                )
                get_db().commit()
                return redirect("/admin/users")
            except sqlite3.IntegrityError:
                error = "That email is already in use."

    users = get_db().execute(
        """
        SELECT id, name, email, role, active
        FROM users
        WHERE role IN ('student', 'staff')
        ORDER BY name
        """
    ).fetchall()

    return render_template(
        "admin_users.html",
        users=users,
        csrf_token=token,
        error=error,
    )
import hmac
import secrets
import sqlite3

from flask import Blueprint, abort, redirect, render_template, request, session
from werkzeug.security import generate_password_hash

from .db import get_db

bp = Blueprint("admin", __name__)


def csrf_token():
    token = session.get("csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def require_admin():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    user = get_db().execute(
        "SELECT role, active, session_version FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return None

    if user["role"] != "admin":
        abort(403)

    return user


@bp.route("/admin/users", methods=["GET", "POST"])
def users_page():
    if require_admin() is None:
        return redirect("/login")

    token = csrf_token()
    error = None

    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent_token, session.get("csrf_token", "")):
            abort(403)

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "")
        password = request.form.get("temporary_password", "")

        if not name or not email:
            error = "Name and email are required."
        elif role not in ("student", "staff"):
            error = "Choose Student or Staff."
        elif not 12 <= len(password) <= 128:
            error = "Temporary password must be 12 to 128 characters."
        else:
            try:
                get_db().execute(
                    """
                    INSERT INTO users
                        (name, email, password_hash, role, active,
                         must_change_password, created_at)
                    VALUES (?, ?, ?, ?, 1, 1,
                            strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                    """,
                    (name, email, generate_password_hash(password), role),
                )
                get_db().commit()
                return redirect("/admin/users")
            except sqlite3.IntegrityError:
                error = "That email is already in use."

    users = get_db().execute(
        """
        SELECT id, name, email, role, active
        FROM users
        WHERE role IN ('student', 'staff')
        ORDER BY name
        """
    ).fetchall()

    return render_template(
        "admin_users.html",
        users=users,
        csrf_token=token,
        error=error,
    )

