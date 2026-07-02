"""
Order construction, submission, and output formatting.

This module sits between the CLI and the API client: it turns validated
user input into a Binance-shaped order payload, sends it, and formats
both the outgoing request and the incoming response for display.
"""

import logging

from .validators import validate_order_request

logger = logging.getLogger("trading_bot")

# Binance Futures uses "STOP" for a stop-limit order (as opposed to
# "STOP_MARKET", which has no limit price). We expose the friendlier
# name "STOP_LIMIT" to the user and translate it here.
_ORDER_TYPE_TO_BINANCE = {
    "MARKET": "MARKET",
    "LIMIT": "LIMIT",
    "STOP_LIMIT": "STOP",
}


def _format_number(value):
    """
    Render a float the way Binance expects: plain decimal notation,
    no scientific notation, no pointless trailing zeros.

    NOTE: this does basic cleanup only. A production bot should also
    round to each symbol's LOT_SIZE / PRICE_FILTER step size (fetched
    from /fapi/v1/exchangeInfo) before sending; see README "Limitations".
    """
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


class OrderManager:
    """Builds order payloads, sends them through a client, and formats results."""

    def __init__(self, client):
        # `client` may be None when only building a --dry-run preview.
        self.client = client

    def build_order_params(self, symbol, side, order_type, quantity, price=None, stop_price=None, time_in_force=None):
        """
        Validate raw CLI input and translate it into the Binance API's
        expected parameter names.

        Returns (normalized, params):
            normalized -- dict of clean Python values, used for display
            params     -- dict ready to pass to client.place_order(**params)
        """
        normalized = validate_order_request(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )

        params = {
            "symbol": normalized["symbol"],
            "side": normalized["side"],
            "type": _ORDER_TYPE_TO_BINANCE[normalized["order_type"]],
            "quantity": _format_number(normalized["quantity"]),
        }

        if normalized["order_type"] in ("LIMIT", "STOP_LIMIT"):
            params["price"] = _format_number(normalized["price"])
            params["timeInForce"] = normalized["time_in_force"]

        if normalized["order_type"] == "STOP_LIMIT":
            params["stopPrice"] = _format_number(normalized["stop_price"])

        return normalized, params

    def send_order(self, params):
        """Submit an already-built order payload. Requires a real client."""
        if self.client is None:
            raise RuntimeError("send_order() called without a configured API client.")
        logger.info("Submitting order: %s", params)
        return self.client.place_order(**params)

    # ---- formatting -----------------------------------------------------

    @staticmethod
    def format_request_summary(normalized):
        lines = [
            "Order Request",
            "-" * 40,
            f"{'Symbol:':<16} {normalized['symbol']}",
            f"{'Side:':<16} {normalized['side']}",
            f"{'Type:':<16} {normalized['order_type']}",
            f"{'Quantity:':<16} {normalized['quantity']}",
        ]
        if normalized["price"] is not None:
            lines.append(f"{'Price:':<16} {normalized['price']}")
        if normalized["stop_price"] is not None:
            lines.append(f"{'Stop Price:':<16} {normalized['stop_price']}")
        if normalized["order_type"] != "MARKET":
            lines.append(f"{'Time In Force:':<16} {normalized['time_in_force']}")
        return "\n".join(lines)

    @staticmethod
    def format_response_summary(response):
        if not response:
            return "(no response)"

        fields = [
            ("orderId", "Order ID"),
            ("symbol", "Symbol"),
            ("status", "Status"),
            ("side", "Side"),
            ("type", "Type"),
            ("origQty", "Requested Qty"),
            ("executedQty", "Executed Qty"),
            ("avgPrice", "Avg Price"),
            ("price", "Order Price"),
            ("stopPrice", "Stop Price"),
            ("timeInForce", "Time In Force"),
            ("updateTime", "Update Time"),
        ]
        lines = ["Order Response", "-" * 40]
        for key, label in fields:
            value = response.get(key)
            if value not in (None, ""):
                lines.append(f"{label:<16} {value}")
        return "\n".join(lines)
