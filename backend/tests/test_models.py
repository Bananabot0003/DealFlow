from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from models import db, User, Vehicle, Order, Document


@pytest.fixture
def model_db():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        db.create_all()
        yield db
        db.session.remove()
        db.drop_all()


def create_records():
    user = User(name="Demo Employee", email="employee@example.test", password_hash="test-hash")
    vehicle = Vehicle(vin="1TESTVIN234567890", year=2020, make="Demo", model="Sedan", asking_price=10000)
    order = Order(user=user, vehicle=vehicle, buyer_name="Test Buyer", sale_price=9500)
    document = Document(order=order, document_type="id_front", storage_key="test/demo-front")
    db.session.add_all([user, vehicle, order, document])
    db.session.commit()
    return user, vehicle, order, document


def test_relationships_and_defaults(model_db):
    user, vehicle, order, document = create_records()
    assert user.role == "employee"
    assert order.status == "draft"
    assert order.user_id == user.id
    assert order.vehicle_id == vehicle.id
    assert user.orders == [order]
    assert vehicle.orders == [order]
    assert order.documents == [document]
    assert document.order_id == order.id
    assert order.created_at is not None


def test_orders_are_owned_by_different_users(model_db):
    employee, vehicle, first, _ = create_records()
    owner = User(name="Demo Owner", email="owner@example.test", password_hash="test-hash", role="owner")
    second = Order(user=owner, vehicle=vehicle, buyer_name="Another Test Buyer")
    db.session.add_all([owner, second])
    db.session.commit()
    assert employee.orders == [first]
    assert owner.orders == [second]
    assert len(vehicle.orders) == 2


def test_order_price_is_independent_of_inventory(model_db):
    _, vehicle, order, _ = create_records()
    vehicle.asking_price = Decimal("11000.00")
    db.session.commit()
    assert order.sale_price == Decimal("9500.00")
    assert order.cash_down == Decimal("0.00")


def test_duplicate_user_email_rejected(model_db):
    create_records()
    db.session.add(User(name="Duplicate", email="employee@example.test", password_hash="test-hash"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_duplicate_vehicle_vin_rejected(model_db):
    _, vehicle, _, _ = create_records()
    db.session.add(Vehicle(vin=vehicle.vin, year=2021, make="Demo", model="Other"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_unknown_role_rejected(model_db):
    db.session.add(User(name="Invalid", email="invalid@example.test", password_hash="test-hash", role="admin"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_order_requires_existing_owner_and_vehicle(model_db):
    db.session.add(Order(user_id=999, vehicle_id=999, buyer_name="Test Buyer"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_deleting_order_removes_document_records(model_db):
    user, vehicle, order, document = create_records()
    user_id, vehicle_id, document_id = user.id, vehicle.id, document.id
    db.session.delete(order)
    db.session.commit()
    assert db.session.get(Document, document_id) is None
    assert db.session.get(User, user_id) is not None
    assert db.session.get(Vehicle, vehicle_id) is not None



def test_bad_vin_length_rejected(model_db):
    db.session.add(Vehicle(vin="SHORT", year=2020, make="Demo", model="Sedan"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_init_db_command():
    from sqlalchemy import inspect

    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    assert runner.invoke(args=["init-db"]).exit_code == 0
    with app.app_context():
        assert set(inspect(db.engine).get_table_names()) == {"users", "vehicles", "orders", "documents"}
