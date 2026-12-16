from .routes.admin_routes import bp as admin_bp
import os
from datetime import timedelta
from pathlib import Path
from .config import Config

from flask import Flask, jsonify

from .database import db
from .routes.auth_routes import bp as auth_bp
from .routes.student_routes import bp as student_bp
from .routes.staff_routes import bp as staff_bp
from .utils.security import csrf_token
from .middleware.authentication import current_user


def create_app():
    app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
    app.config.from_object(Config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in the environment or .env file before starting Flask.")

    database_path = Path(app.root_path).parent / "instance" / "helpdesk.sqlite3"
    database_path.parent.mkdir(parents=True, exist_ok=True)
    app.config["DATABASE"] = str(database_path)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(staff_bp)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": csrf_token(), "signed_in_user": current_user()}

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'",
        )
        return response

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    return app
