import pytest
from werkzeug.security import check_password_hash

from app import create_app
from models import db, User


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def mutate(client, route, data=None):
    token = client.get("/api/auth/session").get_json()["csrf_token"]
    return client.post(route, json=data, headers={"X-CSRF-Token": token})


def test_register_employee_and_hash_password(app):
    client = app.test_client()
    resp = mutate(client, "/api/auth/register", {"name": "Demo", "email": " DEMO@example.test", "password": "testing123", "role": "owner"})
    assert resp.status_code == 201
    assert resp.json["user"]["role"] == "employee"
    user = User.query.one()
    assert user.email == "demo@example.test"
    assert user.password_hash != "testing123"
    assert check_password_hash(user.password_hash, "testing123")
    assert client.get("/api/auth/session").json["user"]["id"] == user.id
    assert "password_hash" not in resp.json["user"]


def test_login_logout(app):
    client = app.test_client()
    data = {"name": "Demo", "email": "demo@example.test", "password": "testing123"}
    assert mutate(client, "/api/auth/register", data).status_code == 201
    assert mutate(client, "/api/auth/logout").json["user"] is None
    assert client.get("/api/auth/session").json["user"] is None
    assert mutate(client, "/api/auth/login", {"email": "DEMO@example.test", "password": "wrong"}).status_code == 401
    assert mutate(client, "/api/auth/login", {"email": "DEMO@example.test", "password": "testing123"}).status_code == 200


def test_invalid_and_duplicate_registration(app):
    client = app.test_client()
    data = {"name": "Demo", "email": "demo@example.test", "password": "testing123"}
    assert mutate(client, "/api/auth/register", {"email": 123}).status_code == 400
    assert mutate(client, "/api/auth/register", data).status_code == 201
    assert mutate(client, "/api/auth/register", {**data, "email": "DEMO@example.test"}).status_code == 400
    assert User.query.count() == 1


def test_csrf_required(app):
    client = app.test_client()
    assert client.post("/api/auth/register", json={}).status_code == 403
    token = client.get("/api/auth/session").json["csrf_token"]
    assert client.post("/api/auth/logout", headers={"X-CSRF-Token": "invalid"}).status_code == 403
    assert client.post("/api/auth/logout", headers={"X-CSRF-Token": token}).status_code == 200


def test_owner_cli_and_role(app):
    result = app.test_cli_runner().invoke(args=["create-owner", "--name", "Owner", "--email", "owner@example.test", "--password", "testing123"])
    assert result.exit_code == 0, result.output
    client = app.test_client()
    result = mutate(client, "/api/auth/login", {"email": "owner@example.test", "password": "testing123"})
    assert result.status_code == 200
    assert result.json["user"]["role"] == "owner"
