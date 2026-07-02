"""
bot
===

Reusable Binance Futures Testnet trading bot components.

Modules:
    client            Low-level signed/unsigned REST client for the
                       Binance USDT-M Futures Testnet API.
    orders            Builds order payloads from validated input, sends
                       them via the client, and formats output for the CLI.
    validators        Pure input-validation functions (no network calls).
    exceptions        Custom exception hierarchy used across the package.
    logging_config    Configures file + console logging for the whole app.
"""

__version__ = "1.0.0"
