#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 45000

Stop-limit order (bonus order type):
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \\
        --quantity 0.01 --price 44900 --stop-price 45000

Preview without sending anything (no API credentials required):
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run

Credentials are read from BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET
(env vars or a .env file), or can be passed explicitly with --api-key/--api-secret.

Note: this targets Binance's "Demo Trading" environment (base URL
https://demo-fapi.binance.com), the current successor to the old
standalone Futures Testnet site. Generate your API key from your regular
Binance account's Demo Trading > API Management page.
"""

import argparse
import logging
import os
import sys

from bot.client import DEFAULT_BASE_URL, BinanceFuturesTestnetClient
from bot.exceptions import BinanceAPIError, BinanceRequestError, ValidationError
from bot.logging_config import LOG_FILE, setup_logging
from bot.orders import OrderManager

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is a soft dependency
    def load_dotenv(*_args, **_kwargs):
        return False


def build_parser():
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument(
        "--type", dest="order_type", required=True,
        help="MARKET, LIMIT, or STOP_LIMIT",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument(
        "--stop-price", dest="stop_price", default=None,
        help="Stop trigger price (required for STOP_LIMIT)",
    )
    parser.add_argument(
        "--time-in-force", dest="time_in_force", default="GTC",
        help="GTC, IOC, or FOK (default: GTC; ignored for MARKET)",
    )

    parser.add_argument("--api-key", dest="api_key", default=None, help="Overrides BINANCE_TESTNET_API_KEY")
    parser.add_argument("--api-secret", dest="api_secret", default=None, help="Overrides BINANCE_TESTNET_API_SECRET")
    parser.add_argument("--base-url", dest="base_url", default=DEFAULT_BASE_URL, help="API base URL")

    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate and build the order but do not send it (no credentials needed)",
    )
    parser.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip the confirmation prompt before sending a live order",
    )
    parser.add_argument(
        "--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log verbosity for the log file/console (default: INFO)",
    )
    return parser


def resolve_credentials(args):
    api_key = args.api_key or os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = args.api_secret or os.environ.get("BINANCE_TESTNET_API_SECRET")
    return api_key, api_secret


def main(argv=None):
    load_dotenv()  # loads a .env file if present; harmless no-op otherwise

    parser = build_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(level=getattr(logging, args.log_level))

    try:
        client = None

        if not args.dry_run:
            api_key, api_secret = resolve_credentials(args)
            if not api_key or not api_secret:
                raise ValidationError(
                    "API credentials are missing. Set BINANCE_TESTNET_API_KEY and "
                    "BINANCE_TESTNET_API_SECRET (env vars or a .env file), pass "
                    "--api-key/--api-secret, or add --dry-run to preview without them."
                )
            client = BinanceFuturesTestnetClient(api_key, api_secret, base_url=args.base_url)

        order_manager = OrderManager(client)

        normalized, params = order_manager.build_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )

        print()
        print(order_manager.format_request_summary(normalized))
        print()

        if args.dry_run:
            print("DRY RUN — order was validated but not sent to Binance.")
            return 0

        if not args.yes:
            answer = input("Send this order to Binance Futures Testnet? [y/N]: ").strip().lower()
            if answer != "y":
                print("\nCancelled — no order was sent.")
                return 0
            print()

        response = order_manager.send_order(params)

        print(order_manager.format_response_summary(response))
        print()
        print(f"SUCCESS — order placed on {normalized['symbol']} (status: {response.get('status', 'UNKNOWN')}).")
        return 0

    except ValidationError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\nFAILED — invalid input: {exc}\n")
        return 2

    except BinanceAPIError as exc:
        logger.error("Binance API error: %s", exc)
        print(f"\nFAILED — Binance API error: {exc}\n")
        return 3

    except BinanceRequestError as exc:
        logger.error("Network error: %s", exc)
        print(f"\nFAILED — network error: {exc}\n")
        return 4

    except KeyboardInterrupt:
        print("\nCancelled by user.")
        return 130

    except Exception as exc:  # top-level safety net so the CLI never stack-traces at the user
        logger.exception("Unexpected error")
        print(f"\nFAILED — unexpected error: {exc}\n")
        print(f"See {LOG_FILE} for full details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
