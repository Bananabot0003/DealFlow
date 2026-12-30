import secrets
from functools import wraps

import click
from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, User


auth = Blueprint("auth", __name__, url_prefix="/api/auth")


def user_data(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def login_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if current_user() is None:
            return jsonify(error="Please log in."), 401
        return view(*args, **kwargs)
    return protected


def csrf_token():
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_hex(24)
    return session["csrf_token"]


def check_csrf():
    if request.path.startswith("/api/") and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        expected = session.get("csrf_token", "")
        received = request.headers.get("X-CSRF-Token", "")
        if not expected or not received.isascii() or not secrets.compare_digest(expected, received):
            return jsonify(error="Session check failed. Refresh the page and try again."), 403


def validate_account(data):
    if not isinstance(data, dict):
        return "Invalid account information."
    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return "Enter a name of 1 to 100 characters."
    if not isinstance(email, str) or len(email.strip()) > 254 or email.count("@") != 1 or not all(email.strip().split("@")) or any(c.isspace() for c in email.strip()):
        return "Enter a valid email address."
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        return "Password must be 8 to 128 characters."
    return None


def add_account(data, role="employee"):
    error = validate_account(data)
    if error:
        raise ValueError(error)
    user = User(name=data["name"].strip(), email=data["email"].strip().lower(),
                password_hash=generate_password_hash(data["password"]), role=role)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError("An account already exists for that email.")
    return user


def begin_session(user):
    session.clear()
    session["user_id"] = user.id
    return {"user": user_data(user), "csrf_token": csrf_token()}


@auth.get("/session")
def session_info():
    user = current_user()
    return jsonify(user=user_data(user) if user else None, csrf_token=csrf_token())


@auth.post("/register")
def register():
    try:
        # Registration never accepts a role supplied by the browser.
        user = add_account(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(begin_session(user)), 201


@auth.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("email"), str) or not isinstance(data.get("password"), str):
        return jsonify(error="Invalid email or password."), 401
    email = data["email"].strip().lower()
    password = data["password"]
    user = User.query.filter_by(email=email).first() if len(email) <= 254 and len(password) <= 128 else None
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify(error="Invalid email or password."), 401
    return jsonify(begin_session(user))


@auth.post("/logout")
def logout():
    session.clear()
    return jsonify(user=None, csrf_token=csrf_token())


def register_owner_command(app):
    @app.cli.command("create-owner")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_owner(name, email, password):
        """Create an owner account locally; never through public registration."""
        try:
            add_account({"name": name, "email": email, "password": password}, role="owner")
            click.echo("Owner account created.")
        except ValueError as exc:
            raise click.ClickException(str(exc))
