"""
Unit tests for bot.validators.

These run offline with no API credentials or network access required:
    python -m unittest discover -s tests
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.exceptions import ValidationError
from bot.validators import validate_order_request


class TestValidateOrderRequest(unittest.TestCase):
    def test_valid_market_order(self):
        result = validate_order_request("btcusdt", "buy", "market", "0.01")
        self.assertEqual(result["symbol"], "BTCUSDT")
        self.assertEqual(result["side"], "BUY")
        self.assertEqual(result["order_type"], "MARKET")
        self.assertEqual(result["quantity"], 0.01)
        self.assertIsNone(result["price"])
        self.assertIsNone(result["stop_price"])

    def test_valid_limit_order(self):
        result = validate_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", price="3200.5")
        self.assertEqual(result["order_type"], "LIMIT")
        self.assertEqual(result["price"], 3200.5)
        self.assertEqual(result["time_in_force"], "GTC")

    def test_valid_stop_limit_order(self):
        result = validate_order_request(
            "BTCUSDT", "BUY", "STOP_LIMIT", "0.01", price="44900", stop_price="45000"
        )
        self.assertEqual(result["order_type"], "STOP_LIMIT")
        self.assertEqual(result["price"], 44900.0)
        self.assertEqual(result["stop_price"], 45000.0)

    def test_hyphenated_stop_limit_alias(self):
        result = validate_order_request(
            "BTCUSDT", "BUY", "stop-limit", "0.01", price="44900", stop_price="45000"
        )
        self.assertEqual(result["order_type"], "STOP_LIMIT")

    def test_invalid_symbol(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTC-USDT!", "BUY", "MARKET", "0.01")

    def test_missing_symbol(self):
        with self.assertRaises(ValidationError):
            validate_order_request("", "BUY", "MARKET", "0.01")

    def test_invalid_side(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "HOLD", "MARKET", "0.01")

    def test_invalid_order_type(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "ICEBERG", "0.01")

    def test_limit_requires_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.01")

    def test_stop_limit_requires_stop_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "STOP_LIMIT", "0.01", price="44900")

    def test_market_order_rejects_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "0.01", price="45000")

    def test_quantity_must_be_positive(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "-1")
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "0")

    def test_quantity_must_be_numeric(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "not-a-number")

    def test_invalid_time_in_force(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.01", price="45000", time_in_force="GTX")


if __name__ == "__main__":
    unittest.main()
