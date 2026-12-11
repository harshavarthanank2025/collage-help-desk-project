import os
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
from pathlib import Path

from flask import Flask, jsonify

from . import db


def create_app():
    app = Flask(__name__)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config["DATABASE"] = str(Path(app.instance_path) / "helpdesk.sqlite3")

    db.init_app(app)

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    return app

