"""
Unit tests for bot.orders.OrderManager.build_order_params.

No client/network is involved: build_order_params is a pure
validate-and-translate step, so these tests run instantly and offline.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.exceptions import ValidationError
from bot.orders import OrderManager


class TestBuildOrderParams(unittest.TestCase):
    def setUp(self):
        self.manager = OrderManager(client=None)

    def test_market_order_params(self):
        normalized, params = self.manager.build_order_params("btcusdt", "buy", "market", "0.01")
        self.assertEqual(params, {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "quantity": "0.01",
        })
        self.assertEqual(normalized["order_type"], "MARKET")

    def test_limit_order_params(self):
        normalized, params = self.manager.build_order_params(
            "ethusdt", "sell", "limit", "1.5", price="3200.50"
        )
        self.assertEqual(params, {
            "symbol": "ETHUSDT",
            "side": "SELL",
            "type": "LIMIT",
            "quantity": "1.5",
            "price": "3200.5",
            "timeInForce": "GTC",
        })

    def test_stop_limit_order_params(self):
        normalized, params = self.manager.build_order_params(
            "btcusdt", "buy", "stop_limit", "0.01", price="44900", stop_price="45000", time_in_force="IOC"
        )
        self.assertEqual(params, {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "STOP",
            "quantity": "0.01",
            "price": "44900",
            "timeInForce": "IOC",
            "stopPrice": "45000",
        })

    def test_number_formatting_avoids_scientific_notation(self):
        _, params = self.manager.build_order_params(
            "BTCUSDT", "BUY", "LIMIT", "0.00010000", price="0.00050000"
        )
        self.assertEqual(params["quantity"], "0.0001")
        self.assertEqual(params["price"], "0.0005")

    def test_invalid_input_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            self.manager.build_order_params("BTCUSDT", "BUY", "LIMIT", "0.01")  # missing price

    def test_send_order_without_client_raises(self):
        _, params = self.manager.build_order_params("BTCUSDT", "BUY", "MARKET", "0.01")
        with self.assertRaises(RuntimeError):
            self.manager.send_order(params)


if __name__ == "__main__":
    unittest.main()
