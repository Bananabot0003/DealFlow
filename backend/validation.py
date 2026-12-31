import re
from decimal import Decimal, InvalidOperation


def text_field(data, field, maximum, required=False):
    value = data.get(field)
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{field.replace('_', ' ').title()} must be text.")
    value = value.strip()
    if (required and not value) or len(value) > maximum:
        raise ValueError(f"Check {field.replace('_', ' ')}.")
    return value or None


def vin_field(data, field="vin", required=True):
    vin = text_field(data, field, 17, required)
    if vin is None:
        return None
    vin = vin.upper()
    if not re.fullmatch("[A-HJ-NPR-Z0-9]{17}", vin):
        raise ValueError("Enter a 17-character VIN without I, O, or Q.")
    return vin


def integer_field(data, field, minimum, maximum, required=False):
    value = data.get(field)
    if value is None or value == "":
        if required:
            raise ValueError(f"Enter {field.replace('_', ' ')}.")
        return None
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(f"{field.replace('_', ' ').title()} must be a whole number.")
    try:
        number = int(value)
    except ValueError:
        raise ValueError(f"{field.replace('_', ' ').title()} must be a whole number.")
    if not minimum <= number <= maximum:
        raise ValueError(f"Check {field.replace('_', ' ')}.")
    return number


def money_field(data, field, optional=False):
    value = data.get(field)
    if value is None or value == "":
        return None if optional else Decimal("0.00")
    if isinstance(value, bool) or not isinstance(value, (int, str, float)) or len(str(value)) > 30:
        raise ValueError(f"Check {field.replace('_', ' ')}.")
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not Decimal("0") <= amount <= Decimal("9999999999.99"):
            raise ValueError
        rounded = amount.quantize(Decimal("0.01"))
        if rounded != amount:
            raise ValueError
        return rounded
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field.replace('_', ' ').title()} must be a nonnegative amount with up to two decimal places.")
