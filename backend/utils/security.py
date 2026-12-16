import hmac
import secrets

from flask import abort, request, session


def csrf_token():
    token = session.get("csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def require_csrf():
    sent = str(request.form.get("csrf_token", ""))
    expected = str(session.get("csrf_token", ""))
    if not expected or not hmac.compare_digest(sent, expected):
        abort(403)
