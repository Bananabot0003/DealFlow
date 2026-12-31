import pytest

from app import create_app
from models import db, User
from auth import add_account


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        for name, role in [("owner", "owner"), ("employee", "employee"), ("other", "employee")]:
            add_account({"name": name, "email": f"{name}@example.test", "password": "testpass123"}, role)
        yield app
        db.session.remove()
        db.drop_all()


def change(client, method, path, data=None):
    token = client.get("/api/auth/session").json["csrf_token"]
    return client.open(path, method=method, json=data, headers={"X-CSRF-Token": token})


def login(app, name):
    client = app.test_client()
    assert change(client, "POST", "/api/auth/login", {"email": f"{name}@example.test", "password": "testpass123"}).status_code == 200
    return client


VEHICLE = {"vin": "1FA6P8TH0J5100001", "year": 2018, "make": "Demo", "model": "Coupe", "mileage": 75000, "asking_price": "10000.00"}


def add_vehicle(client, values=VEHICLE):
    result = change(client, "POST", "/api/vehicles", values)
    assert result.status_code == 201, result.json
    return result.json


def add_order(client, vehicle, **extra):
    values = {"vehicle_id": vehicle["id"], "buyer_name": "Fictional Buyer", "sale_price": "9500.00", **extra}
    result = change(client, "POST", "/api/orders", values)
    assert result.status_code == 201, result.json
    return result.json


def test_protected_resources(app):
    client = app.test_client()
    assert client.get("/api/orders").status_code == 401
    assert client.get("/api/vehicles").status_code == 401
    assert change(client, "POST", "/api/orders", {}).status_code == 401
    assert change(client, "POST", "/api/vehicles", {}).status_code == 401


def test_vehicle_crud_and_roles(app):
    employee = login(app, "employee")
    owner = login(app, "owner")
    vehicle = add_vehicle(employee)
    path = f"/api/vehicles/{vehicle['id']}"
    assert employee.get(path).json["vin"] == VEHICLE["vin"]
    assert len(owner.get("/api/vehicles").json) == 1
    assert change(employee, "PUT", path, {**VEHICLE, "color": "Blue"}).status_code == 403
    assert change(employee, "DELETE", path).status_code == 403
    assert change(owner, "PUT", path, {**VEHICLE, "color": "Blue"}).json["color"] == "Blue"
    assert change(owner, "DELETE", path).status_code == 200
    assert employee.get(path).status_code == 404


def test_vehicle_normalization_duplicates_and_validation(app):
    employee = login(app, "employee")
    result = add_vehicle(employee, {**VEHICLE, "vin": VEHICLE["vin"].lower()})
    assert result["vin"] == VEHICLE["vin"]
    assert change(employee, "POST", "/api/vehicles", VEHICLE).status_code == 409
    for values in [{"vin": "SHORT"}, {"mileage": -1}, {"asking_price": "NaN"}, {"year": True}, {"make": 123}]:
        assert change(employee, "POST", "/api/vehicles", {**VEHICLE, **values}).status_code == 400


def test_order_crud_and_calculation(app):
    employee = login(app, "employee")
    vehicle = add_vehicle(employee)
    order = add_order(employee, vehicle, discount="100.00", trade_allowance="1000.00", trade_payoff="200.00",
                      cash_down="500.00", tax_amount="500.00", title_fees="75.00", document_fee="25.00")
    assert order["created_at"].endswith("+00:00")
    assert order["updated_at"].endswith("+00:00")
    assert order["totals"] == {"subtotal": "9400.00", "after_trade": "8400.00", "tax_and_fees": "600.00", "balance_due": "8700.00", "credit": "0.00"}
    path = f"/api/orders/{order['id']}"
    assert employee.get(path).json["buyer_name"] == "Fictional Buyer"
    assert change(employee, "PUT", path, {**order, "buyer_name": "Edited Buyer"}).json["buyer_name"] == "Edited Buyer"
    assert change(employee, "DELETE", path).status_code == 200
    assert employee.get("/api/orders").json == []


def test_employee_can_only_manage_own_orders(app):
    employee = login(app, "employee")
    other = login(app, "other")
    owner = login(app, "owner")
    vehicle = add_vehicle(employee)
    other_id = User.query.filter_by(name="other").one().id
    order = add_order(employee, vehicle, user_id=other_id, status="finalized")
    assert order["created_by"] == "employee" and order["status"] == "draft"
    path = f"/api/orders/{order['id']}"
    assert other.get("/api/orders").json == []
    assert other.get(path).status_code == 404
    assert change(other, "PUT", path, order).status_code == 404
    assert change(other, "DELETE", path).status_code == 404
    assert len(owner.get("/api/orders").json) == 1
    assert change(owner, "PUT", path, {**order, "buyer_name": "Owner edit", "user_id": other_id}).json["created_by"] == "employee"
    assert change(owner, "DELETE", path).status_code == 200


def test_order_validation_and_vehicle_used_by_order(app):
    employee = login(app, "employee")
    owner = login(app, "owner")
    vehicle = add_vehicle(employee)
    for values in [{"sale_price": "-1"}, {"discount": "10001.00"}, {"cash_down": "1.001"}, {"buyer_name": ""}, {"vehicle_id": 99999}, {"mileage_at_sale": -1}]:
        data = {"vehicle_id": vehicle["id"], "buyer_name": "Demo", "sale_price": "10000.00", **values}
        assert change(employee, "POST", "/api/orders", data).status_code == 400
    order = add_order(employee, vehicle, cash_down="10000.00")
    assert order["totals"]["balance_due"] == "0.00"
    assert order["totals"]["credit"] == "500.00"
    assert change(owner, "DELETE", f"/api/vehicles/{vehicle['id']}").status_code == 409


def test_vin_lookup_uses_existing_inventory(app, monkeypatch):
    employee = login(app, "employee")
    vehicle = add_vehicle(employee)

    def no_network(*args, **kwargs):
        pytest.fail("Existing inventory should not make a network request.")

    monkeypatch.setattr("resources.urlopen", no_network)
    result = employee.get("/api/vehicles/lookup/" + VEHICLE["vin"].lower())
    assert result.json["source"] == "inventory"
    assert result.json["vehicle"] == vehicle
    assert employee.get("/api/vehicles/lookup/INVALID").status_code == 400
    assert app.test_client().get("/api/vehicles/lookup/" + VEHICLE["vin"]).status_code == 401


def test_vin_lookup_decodes_without_creating_vehicle(app, monkeypatch):
    import io
    import json

    employee = login(app, "employee")
    payload = {"Results": [{"ModelYear": "2018", "Make": "FORD", "Model": "Mustang", "Trim": "EcoBoost"}]}

    def fake_response(url, timeout):
        assert "DecodeVinValues/" + VEHICLE["vin"] in url
        assert timeout == 6
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr("resources.urlopen", fake_response)
    result = employee.get("/api/vehicles/lookup/" + VEHICLE["vin"])
    assert result.status_code == 200
    assert result.json == {"source": "nhtsa", "vehicle": {
        "vin": VEHICLE["vin"], "year": 2018, "make": "FORD", "model": "Mustang", "trim": "EcoBoost"}, "warning": False}
    assert employee.get("/api/vehicles").json == []


def test_vin_lookup_manual_fallback(app, monkeypatch):
    import io
    from urllib.error import URLError

    employee = login(app, "employee")
    path = "/api/vehicles/lookup/" + VEHICLE["vin"]
    monkeypatch.setattr("resources.urlopen", lambda *a, **k: io.BytesIO(b'{"Results": []}'))
    assert employee.get(path).status_code == 422

    def unavailable(*args, **kwargs):
        raise URLError("Offline")

    monkeypatch.setattr("resources.urlopen", unavailable)
    assert employee.get(path).status_code == 503
