"""Custom exceptions used across the trading bot."""


class TradingBotError(Exception):
    """Base class for all trading-bot-specific errors."""


class ValidationError(TradingBotError):
    """Raised when user-supplied CLI input fails validation."""


class BinanceAPIError(TradingBotError):
    """
    Raised when Binance responds with an HTTP error status, or with a
    Binance-specific error code/message in the response body.
    """

    def __init__(self, message, status_code=None, binance_code=None):
        super().__init__(message)
        self.status_code = status_code
        self.binance_code = binance_code

    def __str__(self):
        parts = [super().__str__()]
        if self.binance_code is not None:
            parts.append(f"binance_code={self.binance_code}")
        if self.status_code is not None:
            parts.append(f"http_status={self.status_code}")
        return " | ".join(parts)


class BinanceRequestError(TradingBotError):
    """Raised for network-level failures: timeouts, DNS/connection errors, etc."""
