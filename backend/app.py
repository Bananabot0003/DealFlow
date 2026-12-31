import os
import secrets

from flask import Flask, jsonify

from models import db
from auth import auth, check_csrf, register_owner_command
from resources import resources


def create_app(test_config=None):
    app = Flask(__name__)

    database_url = os.environ.get("DATABASE_URL", "sqlite:///dealflow.db")
    # Use the psycopg driver for PostgreSQL connection URLs.
    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
    elif database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE") == "1"

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(auth)
    app.register_blueprint(resources)
    app.before_request(check_csrf)
    register_owner_command(app)

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("DealFlow database tables created.")

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", app="DealFlow")

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5555, debug=True)
