import sqlite3
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine


db = SQLAlchemy()


# Keep foreign key checks enabled when using SQLite for local development.
@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(connection, _record):
    if isinstance(connection, sqlite3.Connection):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def utc_now():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('owner', 'employee')", name="valid_user_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    orders = db.relationship("Order", back_populates="user")


class Vehicle(db.Model):
    __tablename__ = "vehicles"
    __table_args__ = (
        db.CheckConstraint("length(vin) = 17", name="valid_vin_length"),
    )

    id = db.Column(db.Integer, primary_key=True)
    vin = db.Column(db.String(17), nullable=False, unique=True)
    year = db.Column(db.Integer, nullable=False)
    make = db.Column(db.String(60), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    trim = db.Column(db.String(100))
    color = db.Column(db.String(60))
    mileage = db.Column(db.Integer)
    stock_number = db.Column(db.String(40))
    engine = db.Column(db.String(100))
    asking_price = db.Column(db.Numeric(12, 2))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    orders = db.relationship("Order", back_populates="vehicle")


class Order(db.Model):
    __tablename__ = "orders"
    __table_args__ = (
        db.CheckConstraint("status IN ('draft', 'finalized')", name="valid_order_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="draft")

    # Store buyer details with the order, not in a separate customer database.
    buyer_name = db.Column(db.String(150), nullable=False)
    buyer_phone = db.Column(db.String(30))
    buyer_email = db.Column(db.String(254))
    buyer_address = db.Column(db.String(200))
    buyer_city = db.Column(db.String(100))
    buyer_state = db.Column(db.String(30))
    buyer_zip = db.Column(db.String(15))
    mileage_at_sale = db.Column(db.Integer)
    co_buyer_name = db.Column(db.String(150))
    trade_vin = db.Column(db.String(17))
    trade_year = db.Column(db.Integer)
    trade_make = db.Column(db.String(60))
    trade_model = db.Column(db.String(100))
    trade_mileage = db.Column(db.Integer)
    trade_lienholder = db.Column(db.String(150))

    # The agreed price belongs to this order, not the vehicle inventory record.
    sale_price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    discount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    trade_allowance = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    trade_payoff = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    cash_down = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    title_fees = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    document_fee = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    ad_valorem = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    warranty = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="orders")
    vehicle = db.relationship("Vehicle", back_populates="orders")
    documents = db.relationship("Document", back_populates="order", cascade="all, delete-orphan")


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type = db.Column(db.String(40), nullable=False)
    storage_key = db.Column(db.String(255), nullable=False, unique=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    # This table stores file references only; actual private file uploads arrive later.
    order = db.relationship("Order", back_populates="documents")
