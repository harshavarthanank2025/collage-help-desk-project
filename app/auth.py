import hmac
import secrets
import time

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .db import get_db

bp = Blueprint("auth", __name__)


def new_csrf_token():
    token = secrets.token_urlsafe(32)
    session["csrf_token"] = token
    return token


@bp.route("/login", methods=["GET", "POST"])
def login():
    token = session.get("csrf_token") or new_csrf_token()
    error = None

    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent_token, session.get("csrf_token", "")):
            abort(403)

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if (
            user is None
            or not user["active"]
            or not check_password_hash(user["password_hash"], password)
        ):
            error = "Invalid email or password."
            return render_template(
                "login.html", csrf_token=token, error=error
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

    return render_template("login.html", csrf_token=token, error=error)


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
        "home.html",
        name=user["name"],
        role=user["role"],
        csrf_token=session.get("csrf_token", ""),
    )
@bp.post("/logout")
def logout():
    sent_token = request.form.get("csrf_token", "")
    expected_token = session.get("csrf_token", "")

    if not hmac.compare_digest(sent_token, expected_token):
        abort(403)

    session.clear()
    return redirect(url_for("auth.login"))
