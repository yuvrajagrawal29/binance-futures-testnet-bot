"""
Low-level REST client for the Binance USDT-M Futures Demo Trading
(testnet) API.

This talks directly to the API via `requests` (no python-binance
dependency) so signing and error handling are fully explicit. Every
request and response is logged; API-level errors and network failures
are raised as typed exceptions so the CLI layer can handle them cleanly.

Base URL note: Binance folded the old standalone "Futures Testnet"
website (testnet.binancefuture.com, GitHub login) into a "Demo Trading"
feature inside the regular Binance account/app. The current official
REST base URL for that environment is https://demo-fapi.binance.com
(see https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info).
Generate keys via your Binance account's Demo Trading > API Management
page, not the old testnet site.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

from .exceptions import BinanceAPIError, BinanceRequestError

logger = logging.getLogger("trading_bot")

DEFAULT_BASE_URL = "https://demo-fapi.binance.com"


class BinanceFuturesTestnetClient:
    """Thin, explicit wrapper around a handful of Futures Testnet endpoints."""

    def __init__(self, api_key, api_secret, base_url=DEFAULT_BASE_URL, timeout=10, recv_window=5000):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret are both required.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ---- internals ---------------------------------------------------

    def _sign(self, params):
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return query_string, signature

    def _request(self, method, endpoint, params=None, signed=False):
        params = dict(params or {})
        url = f"{self.base_url}{endpoint}"
        request_kwargs = {}

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["recvWindow"] = self.recv_window
            query_string, signature = self._sign(params)
            url = f"{url}?{query_string}&signature={signature}"
        else:
            request_kwargs["params"] = params

        # Note: the API key travels in a header, never in params, so it's
        # safe to log `params` in full without leaking secrets.
        logger.info("REQUEST  %s %s | params=%s", method, endpoint, params)

        try:
            response = self.session.request(method, url, timeout=self.timeout, **request_kwargs)
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout calling %s %s: %s", method, endpoint, exc)
            raise BinanceRequestError(f"Request to {endpoint} timed out after {self.timeout}s.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error calling %s %s: %s", method, endpoint, exc)
            raise BinanceRequestError(
                f"Could not connect to {self.base_url}. Check your network connection."
            ) from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Request error calling %s %s: %s", method, endpoint, exc)
            raise BinanceRequestError(str(exc)) from exc

        logger.info(
            "RESPONSE %s %s | status=%s | body=%s",
            method, endpoint, response.status_code, response.text,
        )

        try:
            data = response.json()
        except ValueError as exc:
            logger.error("Non-JSON response from %s %s: %s", method, endpoint, response.text[:500])
            raise BinanceAPIError(
                f"Received a non-JSON response from Binance: {response.text[:200]!r}",
                status_code=response.status_code,
            ) from exc

        if not response.ok:
            code = data.get("code") if isinstance(data, dict) else None
            msg = data.get("msg") if isinstance(data, dict) else str(data)
            logger.error("Binance API error on %s %s: code=%s msg=%s", method, endpoint, code, msg)
            raise BinanceAPIError(
                msg or "Unknown Binance API error.",
                status_code=response.status_code,
                binance_code=code,
            )

        return data

    # ---- public (unsigned) endpoints ----------------------------------

    def ping(self):
        return self._request("GET", "/fapi/v1/ping")

    def get_server_time(self):
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self, symbol=None):
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    # ---- signed (account/trade) endpoints -----------------------------

    def get_account_info(self):
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs):
        """
        POST /fapi/v1/order

        Pass Binance's own field names as kwargs, e.g.:
            place_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity="0.01")
        None-valued kwargs are dropped so callers can pass optional fields
        (price, stopPrice, timeInForce) unconditionally.
        """
        params = {k: v for k, v in kwargs.items() if v is not None}
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol, order_id):
        return self._request(
            "GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True
        )

    def cancel_order(self, symbol, order_id):
        return self._request(
            "DELETE", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True
        )
