from .database import db    app.config.from_object(Config)
from .routes.admin_routes import bp as admin_bp
import os
from datetime import timedelta
from pathlib import Path

from flask import Flask, jsonify

from .database import db
from .routes.auth_routes import bp as auth_bp


def create_app():
    app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
    app.config.from_object(Config)

    database_path = Path(app.root_path).parent / "instance" / "helpdesk.sqlite3"
    database_path.parent.mkdir(parents=True, exist_ok=True)
    app.config["DATABASE"] = str(database_path)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    return app
