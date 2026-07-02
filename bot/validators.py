"""
Pure input-validation functions.

Nothing in this module touches the network — it only checks that CLI
input is well-formed before it's turned into an API request. Keeping
this separate makes it trivial to unit test and reuse (e.g. from a
future web UI) without pulling in `requests`.
"""

import re

from .exceptions import ValidationError

SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
VALID_TIME_IN_FORCE = {"GTC", "IOC", "FOK"}


def validate_symbol(symbol):
    if symbol is None or not str(symbol).strip():
        raise ValidationError("Symbol is required (e.g. BTCUSDT).")
    symbol = str(symbol).strip().upper()
    if not SYMBOL_RE.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected an uppercase alphanumeric "
            f"pair like 'BTCUSDT' (5-20 characters, no spaces or punctuation)."
        )
    return symbol


def validate_side(side):
    if side is None or not str(side).strip():
        raise ValidationError("Side is required (BUY or SELL).")
    side = str(side).strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return side


def validate_order_type(order_type):
    if order_type is None or not str(order_type).strip():
        raise ValidationError("Order type is required (MARKET, LIMIT, or STOP_LIMIT).")
    order_type = str(order_type).strip().upper().replace("-", "_")
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def _validate_positive_number(value, field_label):
    if value is None:
        raise ValidationError(f"{field_label} is required.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_label} must be a number, got '{value}'.")
    if number <= 0:
        raise ValidationError(f"{field_label} must be greater than 0, got {number}.")
    return number


def validate_quantity(quantity):
    return _validate_positive_number(quantity, "Quantity")


def validate_price(price, field_label="Price"):
    return _validate_positive_number(price, field_label)


def validate_time_in_force(tif):
    if tif is None or not str(tif).strip():
        return "GTC"
    tif = str(tif).strip().upper()
    if tif not in VALID_TIME_IN_FORCE:
        raise ValidationError(
            f"Invalid time in force '{tif}'. Must be one of {sorted(VALID_TIME_IN_FORCE)}."
        )
    return tif


def validate_order_request(symbol, side, order_type, quantity, price=None, stop_price=None, time_in_force=None):
    """
    Validate a full order request and return a normalized dict of
    Python-native values (str/float). Raises ValidationError with a
    human-readable message on the first problem found.
    """
    normalized = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": None,
        "stop_price": None,
        "time_in_force": validate_time_in_force(time_in_force),
    }

    order_type = normalized["order_type"]

    if order_type == "MARKET":
        if price is not None or stop_price is not None:
            raise ValidationError("MARKET orders must not include a price or stop price.")

    elif order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        if stop_price is not None:
            raise ValidationError("LIMIT orders must not include a stop price (use STOP_LIMIT).")
        normalized["price"] = validate_price(price, "Price")

    elif order_type == "STOP_LIMIT":
        if price is None:
            raise ValidationError("Price is required for STOP_LIMIT orders.")
        if stop_price is None:
            raise ValidationError("Stop price is required for STOP_LIMIT orders.")
        normalized["price"] = validate_price(price, "Price")
        normalized["stop_price"] = validate_price(stop_price, "Stop price")

    return normalized
