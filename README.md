# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI for placing **Market**, **Limit**, and **Stop-Limit**
orders on Binance's USDT-M Futures Testnet, with input validation, structured
logging, and clean error handling.

```
trading_bot/
  bot/
    __init__.py
    client.py          # Signed/unsigned REST client (requests + HMAC-SHA256)
    orders.py           # Builds order payloads, sends them, formats output
    validators.py        # Pure input validation (no network)
    exceptions.py        # ValidationError / BinanceAPIError / BinanceRequestError
    logging_config.py    # Rotating file + console logging
  cli.py                 # argparse CLI entry point
  tests/                 # Offline unit tests (validators + order building)
  requirements.txt
  .env.example
  README.md
```

## 1. Setup

**Register & get API keys**

Binance folded the old standalone Futures Testnet site into a **Demo
Trading** feature inside your regular Binance account (the old
`testnet.binancefuture.com` + GitHub-login flow is deprecated).

1. Log in to https://www.binance.com with your normal Binance account
   (create one free if you don't have one — no ID verification needed
   just to use Demo Trading).
2. Switch into **Demo Trading** mode (usually under the Futures menu, or
   you'll be redirected there automatically the first time).
3. Open **API Management** from within Demo Trading and generate a
   **Demo Trading API key/secret** pair (separate from any real API
   keys on your account).
4. Demo Trading accounts are pre-loaded with virtual USDT; look for a
   "get test funds" / top-up option if you run low.

The bot's default base URL is `https://demo-fapi.binance.com`, the
current REST endpoint for this environment. You shouldn't need to
change `--base-url` unless Binance updates it again.

**Install**
```bash
cd trading_bot
python3 -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
```

**Configure credentials**
```bash
cp .env.example .env
# then edit .env and paste in your key/secret
```
`cli.py` loads `.env` automatically. You can also export the variables directly,
or pass `--api-key` / `--api-secret` on the command line.

## 2. Usage

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 45000

# Stop-limit order (bonus third order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
    --quantity 0.01 --price 44900 --stop-price 45000

# Preview only — validates and prints the request but sends nothing,
# and does NOT require API credentials:
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run

# Skip the "are you sure?" confirmation prompt (useful for scripting):
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 -y
```

By default, before sending a **live** order the CLI prints the request summary
and asks for a `[y/N]` confirmation. Pass `-y` / `--yes` to skip that.

### All options
| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT` (case-insensitive) |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | yes | order quantity |
| `--price` | for LIMIT/STOP_LIMIT | limit price |
| `--stop-price` | for STOP_LIMIT | trigger price |
| `--time-in-force` | no | `GTC` (default), `IOC`, or `FOK` |
| `--api-key` / `--api-secret` | no | overrides env vars |
| `--base-url` | no | defaults to `https://testnet.binancefuture.com` |
| `--dry-run` | no | validate/preview only, no order sent, no credentials needed |
| `-y` / `--yes` | no | skip the confirmation prompt |
| `--log-level` | no | `DEBUG`/`INFO`/`WARNING`/`ERROR` (default `INFO`) |

### Example output
```
Order Request
----------------------------------------
Symbol:          BTCUSDT
Side:            BUY
Type:            LIMIT
Quantity:        0.01
Price:           45000.0
Time In Force:   GTC

Send this order to Binance Futures Testnet? [y/N]: y

Order Response
----------------------------------------
Order ID         12345678
Symbol           BTCUSDT
Status           NEW
Side             BUY
Type             LIMIT
Requested Qty    0.01
Executed Qty     0
Order Price      45000.0
Time In Force    GTC

SUCCESS — order placed on BTCUSDT (status: NEW).
```

## 3. Logging

Every request, response, and error is logged to `trading_bot/logs/trading_bot.log`
(rotating, 5 MB × 3 backups) as well as the console. The log includes the exact
parameters sent and the raw response body, which is invaluable for debugging
rejected orders — note the log file may contain account details, so don't
commit it (already covered by `.gitignore`).

## 4. Error handling

Three error types are raised deliberately and caught at the CLI boundary so
the app always exits cleanly with a clear message and a distinct exit code:

| Exception | Cause | Exit code |
|---|---|---|
| `ValidationError` | bad/missing CLI input, missing credentials | 2 |
| `BinanceAPIError` | Binance rejected the request (bad symbol, insufficient margin, filter violation, bad signature, etc.) | 3 |
| `BinanceRequestError` | timeout / connection failure reaching Binance | 4 |

Any other unexpected exception is caught, logged with a full traceback, and
reported without crashing the CLI (exit code 1).

## 5. Testing

Unit tests cover `validators.py` and `orders.py` (payload building) and run
fully offline — no API credentials or network access required:
```bash
python -m unittest discover -s tests -v
```

## 6. Known limitations / possible next steps

- **Precision/step size**: quantities and prices are checked for being
  positive numbers, but are not rounded to each symbol's `LOT_SIZE` /
  `PRICE_FILTER` step size. A production version should call
  `GET /fapi/v1/exchangeInfo` and round accordingly before submitting.
- **Position mode / leverage**: the bot assumes your testnet account's
  default one-way position mode and leverage settings; it doesn't set
  leverage or margin type.
- Only `MARKET`, `LIMIT`, and `STOP_LIMIT` are implemented. OCO/TWAP/Grid
  would build on the same `client.place_order()` / validation pattern.

## Disclaimer

This project talks to the **Binance Futures Testnet only** (fake funds, fake
fills). Do not point `--base-url` at the production Binance API without
carefully re-reviewing the code — it was written for testnet use.
