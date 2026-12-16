DEFAULT_CATEGORIES = ("Facilities", "IT", "Library", "Hostel", "Other")


def seed_categories(db):
    db.executemany(
        "INSERT OR IGNORE INTO categories (name) VALUES (?)",
        [(name,) for name in DEFAULT_CATEGORIES],
    )
