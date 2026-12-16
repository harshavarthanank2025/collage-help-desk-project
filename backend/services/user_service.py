from .auth_service import hash_password


def normalize_email(email):
    return email.strip().lower()


def password_length_is_valid(password):
    return 12 <= len(password) <= 128


def create_user(db, name, email, password, role, must_change_password):
    db.execute(
        """INSERT INTO users
           (name, email, password_hash, role, active, must_change_password, created_at)
           VALUES (?, ?, ?, ?, 1, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
        (name.strip(), normalize_email(email), hash_password(password), role,
         int(must_change_password)),
    )
    db.commit()
