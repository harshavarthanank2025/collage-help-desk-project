from flask import session

from ..database.db import get_db
from ..models.user import User


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    user = get_db().execute(
        "SELECT id, name, email, role, active, session_version, must_change_password "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return None

    return User.from_row(user)
