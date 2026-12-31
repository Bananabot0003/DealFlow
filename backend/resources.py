from datetime import timezone
from decimal import Decimal
import json
from urllib.error import URLError
from urllib.request import urlopen

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from auth import current_user, login_required
from models import db, Vehicle, Order
from validation import text_field, vin_field, integer_field, money_field


resources = Blueprint("resources", __name__, url_prefix="/api")

VEHICLE_TEXT = {"make": 60, "model": 100, "trim": 100, "color": 60, "stock_number": 40, "engine": 100}
ORDER_TEXT = {"buyer_name": 150, "buyer_phone": 30, "buyer_email": 254, "buyer_address": 200,
              "buyer_city": 100, "buyer_state": 30, "buyer_zip": 15, "co_buyer_name": 150,
              "trade_make": 60, "trade_model": 100, "trade_lienholder": 150}
MONEY_FIELDS = ("sale_price", "discount", "trade_allowance", "trade_payoff", "cash_down",
                "tax_amount", "title_fees", "document_fee", "ad_valorem", "warranty")


def dollars(value):
    return str(value.quantize(Decimal("0.01"))) if value is not None else None


def vehicle_data(vehicle):
    return {"id": vehicle.id, "vin": vehicle.vin, "year": vehicle.year,
            **{field: getattr(vehicle, field) for field in VEHICLE_TEXT},
            "mileage": vehicle.mileage, "asking_price": dollars(vehicle.asking_price)}


def order_totals(order):
    subtotal = order.sale_price - order.discount
    net = subtotal - order.trade_allowance
    fees = order.tax_amount + order.title_fees + order.document_fee + order.ad_valorem + order.warranty
    balance = net + fees + order.trade_payoff - order.cash_down
    return {"subtotal": dollars(subtotal), "after_trade": dollars(net), "tax_and_fees": dollars(fees),
            "balance_due": dollars(max(balance, Decimal("0"))), "credit": dollars(max(-balance, Decimal("0")))}


def utc_timestamp(value):
    # SQLite returns naive timestamps; the stored values are UTC.
    return value.replace(tzinfo=timezone.utc).isoformat() if value.tzinfo is None else value.isoformat()


def order_data(order):
    return {"id": order.id, "user_id": order.user_id, "created_by": order.user.name,
            "vehicle_id": order.vehicle_id, "vehicle": vehicle_data(order.vehicle),
            "status": order.status, **{field: getattr(order, field) for field in ORDER_TEXT},
            "mileage_at_sale": order.mileage_at_sale, "trade_vin": order.trade_vin,
            "trade_year": order.trade_year, "trade_mileage": order.trade_mileage,
            **{field: dollars(getattr(order, field)) for field in MONEY_FIELDS},
            "totals": order_totals(order), "created_at": utc_timestamp(order.created_at),
            "updated_at": utc_timestamp(order.updated_at)}


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Enter valid form information.")
    return data


def vehicle_values(data):
    values = {field: text_field(data, field, maximum, field in ("make", "model"))
              for field, maximum in VEHICLE_TEXT.items()}
    values["vin"] = vin_field(data)
    values["year"] = integer_field(data, "year", 1900, 2100, required=True)
    values["mileage"] = integer_field(data, "mileage", 0, 10000000)
    values["asking_price"] = money_field(data, "asking_price", optional=True)
    return values


def order_values(data):
    values = {field: text_field(data, field, maximum, field == "buyer_name")
              for field, maximum in ORDER_TEXT.items()}
    vehicle_id = integer_field(data, "vehicle_id", 1, 2147483647, required=True)
    if db.session.get(Vehicle, vehicle_id) is None:
        raise ValueError("Select a vehicle that exists.")
    values["vehicle_id"] = vehicle_id
    values["mileage_at_sale"] = integer_field(data, "mileage_at_sale", 0, 10000000)
    values["trade_vin"] = vin_field(data, "trade_vin", required=False)
    values["trade_year"] = integer_field(data, "trade_year", 1900, 2100)
    values["trade_mileage"] = integer_field(data, "trade_mileage", 0, 10000000)
    for field in MONEY_FIELDS:
        values[field] = money_field(data, field)
    if values["discount"] > values["sale_price"]:
        raise ValueError("Discount cannot exceed the sale price.")
    if values["buyer_email"]:
        email = values["buyer_email"].lower()
        if email.count("@") != 1 or not all(email.split("@")) or any(c.isspace() for c in email):
            raise ValueError("Enter a valid buyer email.")
        values["buyer_email"] = email
    if values["buyer_state"]:
        values["buyer_state"] = values["buyer_state"].upper()
    return values


def save_record(record, values):
    for key, value in values.items():
        setattr(record, key, value)
    db.session.add(record)
    db.session.commit()


def visible_orders():
    user = current_user()
    query = Order.query
    return query if user.role == "owner" else query.filter_by(user_id=user.id)


@resources.get("/vehicles")
@login_required
def list_vehicles():
    return jsonify([vehicle_data(vehicle) for vehicle in Vehicle.query.order_by(Vehicle.year.desc(), Vehicle.make).all()])


@resources.get("/vehicles/lookup/<vin>")
@login_required
def lookup_vehicle(vin):
    try:
        vin = vin_field({"vin": vin})
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    existing = Vehicle.query.filter_by(vin=vin).first()
    if existing:
        return jsonify(source="inventory", vehicle=vehicle_data(existing))

    # The VIN is validated before it is used in the fixed NHTSA URL.
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json"
    try:
        with urlopen(url, timeout=6) as response:
            result = json.load(response)["Results"][0]
        year = int(result["ModelYear"])
        make = result["Make"].strip()
        model = result["Model"].strip()
        if not make or not model or not 1900 <= year <= 2100:
            raise ValueError("Missing vehicle details")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return jsonify(error="VIN details could not be decoded. Check the VIN or enter the vehicle manually."), 422
    except (URLError, OSError):
        return jsonify(error="VIN lookup is unavailable. Enter the vehicle manually."), 503

    return jsonify(source="nhtsa", vehicle={"vin": vin, "year": year, "make": make,
                  "model": model, "trim": result.get("Trim") or ""},
                  warning=result.get("ErrorCode", "0") != "0")


@resources.get("/vehicles/<int:vehicle_id>")
@login_required
def get_vehicle(vehicle_id):
    vehicle = db.session.get(Vehicle, vehicle_id)
    return jsonify(vehicle_data(vehicle)) if vehicle else (jsonify(error="Vehicle not found."), 404)


@resources.post("/vehicles")
@login_required
def create_vehicle():
    try:
        vehicle = Vehicle()
        save_record(vehicle, vehicle_values(json_body()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="A vehicle with that VIN already exists."), 409
    return jsonify(vehicle_data(vehicle)), 201


@resources.put("/vehicles/<int:vehicle_id>")
@login_required
def update_vehicle(vehicle_id):
    if current_user().role != "owner":
        return jsonify(error="Only the owner can change shared vehicle records."), 403
    vehicle = db.session.get(Vehicle, vehicle_id)
    if vehicle is None:
        return jsonify(error="Vehicle not found."), 404
    try:
        values = vehicle_values(json_body())
        if vehicle.orders and values["vin"] != vehicle.vin:
            return jsonify(error="Cannot change the VIN of a vehicle used on an order."), 409
        save_record(vehicle, values)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="A vehicle with that VIN already exists."), 409
    return jsonify(vehicle_data(vehicle))


@resources.delete("/vehicles/<int:vehicle_id>")
@login_required
def delete_vehicle(vehicle_id):
    if current_user().role != "owner":
        return jsonify(error="Only the owner can delete shared vehicle records."), 403
    vehicle = db.session.get(Vehicle, vehicle_id)
    if vehicle is None:
        return jsonify(error="Vehicle not found."), 404
    if vehicle.orders:
        return jsonify(error="This vehicle is used by a buyer's order."), 409
    try:
        db.session.delete(vehicle)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="This vehicle is used by a buyer's order."), 409
    return jsonify(message="Vehicle deleted.")


@resources.get("/orders")
@login_required
def list_orders():
    return jsonify([order_data(order) for order in visible_orders().order_by(Order.updated_at.desc()).all()])


@resources.get("/orders/<int:order_id>")
@login_required
def get_order(order_id):
    order = visible_orders().filter_by(id=order_id).first()
    return jsonify(order_data(order)) if order else (jsonify(error="Order not found."), 404)


@resources.post("/orders")
@login_required
def create_order():
    try:
        order = Order(user_id=current_user().id)
        save_record(order, order_values(json_body()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Unable to save order. Check the selected vehicle."), 409
    return jsonify(order_data(order)), 201


@resources.put("/orders/<int:order_id>")
@login_required
def update_order(order_id):
    order = visible_orders().filter_by(id=order_id).first()
    if order is None:
        return jsonify(error="Order not found."), 404
    if order.status != "draft":
        return jsonify(error="Only drafts can be edited."), 409
    try:
        save_record(order, order_values(json_body()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Unable to save order. Check the selected vehicle."), 409
    return jsonify(order_data(order))


@resources.delete("/orders/<int:order_id>")
@login_required
def delete_order(order_id):
    order = visible_orders().filter_by(id=order_id).first()
    if order is None:
        return jsonify(error="Order not found."), 404
    if order.status != "draft":
        return jsonify(error="Only drafts can be deleted."), 409
    db.session.delete(order)
    db.session.commit()
    return jsonify(message="Order deleted.")
