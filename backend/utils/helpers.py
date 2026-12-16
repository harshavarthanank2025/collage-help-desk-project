def normalize_email(email):
    return email.strip().lower()


def utc_now_sql():
    return "strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"
