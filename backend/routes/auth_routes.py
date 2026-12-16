import hmac
import sqlite3
import secrets
import time

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from ..database.db import get_db
from ..services.auth_service import hash_password, verify_password
from ..services.user_service import create_user, normalize_email
from ..utils.validators import valid_email, valid_name, valid_password

bp = Blueprint("auth", __name__)


def new_csrf_token():
    token = secrets.token_urlsafe(32)
    session["csrf_token"] = token
    return token


@bp.route("/login", methods=["GET", "POST"])
def login():
    token = session.get("csrf_token") or new_csrf_token()
    error = None
    registered = request.args.get("registered") == "1"

    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        expected_token = session.get("csrf_token", "")
        if not expected_token or not hmac.compare_digest(sent_token, expected_token):
            abort(403)

        email = normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if (
            user is None
            or not user["active"]
            or not verify_password(user["password_hash"], password)
        ):
            error = "Invalid email or password."
            return render_template(
                "login.html", csrf_token=token, error=error, registered=False
            )

        session.clear()
        new_csrf_token()
        session.permanent = True
        session["user_id"] = user["id"]
        session["session_version"] = user["session_version"]
        session["signed_in_at"] = time.time()

        if user["must_change_password"]:
            return redirect("/account/password")

        return redirect(url_for("auth.home"))

    return render_template(
        "login.html", csrf_token=token, error=error, registered=registered
    )


@bp.route("/register", methods=["GET", "POST"])
def register():
    token = session.get("csrf_token") or new_csrf_token()
    error = None
    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        expected_token = session.get("csrf_token", "")
        if not expected_token or not hmac.compare_digest(sent_token, expected_token):
            abort(403)
        name = request.form.get("name", "").strip()
        email = normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirm", "")
        if not valid_name(name):
            error = "Name must be 1 to 100 characters."
        elif not valid_email(email):
            error = "Enter a valid email address."
        elif not valid_password(password):
            error = "Password must be 12 to 128 characters."
        elif password != confirmation:
            error = "Passwords do not match."
        else:
            try:
                create_user(get_db(), name, email, password, "student", False)
                return redirect(url_for("auth.login", registered="1"))
            except sqlite3.IntegrityError:
                error = "An account with that email already exists."
    return render_template("register.html", csrf_token=token, error=error)


@bp.get("/")
def home():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("auth.login"))

    user = get_db().execute(
        "SELECT name, role, active, session_version FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return redirect(url_for("auth.login"))

    return render_template(
        "index.html",
        name=user["name"],
        role=user["role"],
        csrf_token=session.get("csrf_token", ""),
    )
@bp.post("/logout")
def logout():
    sent_token = request.form.get("csrf_token", "")
    expected_token = session.get("csrf_token", "")

    if not expected_token or not hmac.compare_digest(sent_token, expected_token):
        abort(403)

    session.clear()
    return redirect(url_for("auth.login"))

@bp.route("/account/password", methods=["GET", "POST"])
def change_password():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("auth.login"))

    user = get_db().execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return redirect(url_for("auth.login"))

    token = session.get("csrf_token") or new_csrf_token()
    error = None

    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        expected_token = session.get("csrf_token", "")
        if not expected_token or not hmac.compare_digest(sent_token, expected_token):
            abort(403)

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("new_password_confirm", "")

        if not verify_password(user["password_hash"], current_password):
            error = "Current password is incorrect."
        elif not valid_password(new_password):
            error = "New password must be 12 to 128 characters."
        elif new_password != confirmation:
            error = "New passwords do not match."
        else:
            new_version = user["session_version"] + 1
            get_db().execute(
                """
                UPDATE users
                SET password_hash = ?, must_change_password = 0,
                    session_version = ?
                WHERE id = ?
                """,
                (hash_password(new_password), new_version, user_id),
            )
            get_db().commit()

            session.clear()
            session["user_id"] = user_id
            session["session_version"] = new_version
            session["signed_in_at"] = time.time()
            session.permanent = True
            new_csrf_token()
            return redirect(url_for("auth.home"))

    return render_template("change_password.html", csrf_token=token, error=error)
