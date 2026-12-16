from flask import abort


def require_role(user, role):
    if user is not None and user["role"] != role:
        abort(403)
    return user
