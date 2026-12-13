import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    schema_path = Path(current_app.root_path) / "database" / "schema.sql"
    db.executescript(schema_path.read_text(encoding="utf-8"))

    categories = ["Facilities", "IT", "Library", "Hostel", "Other"]
    db.executemany(
        "INSERT OR IGNORE INTO categories (name) VALUES (?)",
        [(name,) for name in categories],
    )
    db.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("Initialized the database.")


@click.command("create-admin")
def create_admin_command():
    name = click.prompt("Admin name").strip()
    email = click.prompt("Admin email").strip().lower()
    password = click.prompt(
        "Admin password",
        hide_input=True,
        confirmation_prompt=True,
    )

    if not name or not email:
        raise click.ClickException("Name and email are required.")
    if not 12 <= len(password) <= 128:
        raise click.ClickException("Password must be 12 to 128 characters.")

    db = get_db()
    try:
        db.execute(
            """
            INSERT INTO users
                (name, email, password_hash, role, active,
                 must_change_password, created_at)
            VALUES (?, ?, ?, 'admin', 1, 0, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            """,
            (name, email, generate_password_hash(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise click.ClickException("That email is already in use.")

    click.echo("Admin account created.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_admin_command)
