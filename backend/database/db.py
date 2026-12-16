import sqlite3
from pathlib import Path

import click
from flask import current_app, g

from ..services.auth_service import hash_password
from ..utils.validators import valid_name, valid_email, valid_password
from ..services.user_service import normalize_email

from .seed import seed_categories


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

    seed_categories(db)
    db.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("Initialized the database.")


@click.command("create-admin")
def create_admin_command():
    name = click.prompt("Admin name").strip()
    email = normalize_email(click.prompt("Admin email"))
    password = click.prompt(
        "Admin password",
        hide_input=True,
        confirmation_prompt=True,
    )

    if not valid_name(name) or not valid_email(email):
        raise click.ClickException("Name and email are required.")
    if not valid_password(password):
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
            (name, email, hash_password(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise click.ClickException("That email is already in use.")

    click.echo("Admin account created.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_admin_command)
