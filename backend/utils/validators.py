import re

from ..services.user_service import password_length_is_valid


def valid_name(name):
    return 1 <= len(name.strip()) <= 100


def valid_email(email):
    value = email.strip()
    return (
        3 <= len(value) <= 254
        and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value) is not None
    )


def valid_password(password):
    return password_length_is_valid(password)


def valid_comment(body):
    return 1 <= len(body.strip()) <= 2000
