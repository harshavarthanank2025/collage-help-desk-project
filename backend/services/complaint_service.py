def add_comment(db, ticket_id, author_id, body):
    db.execute(
        "INSERT INTO comments (ticket_id, author_id, body, created_at) "
        "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
        (ticket_id, author_id, body),
    )
    db.execute(
        "UPDATE tickets SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
        (ticket_id,),
    )
    db.commit()
