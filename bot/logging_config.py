"""
Centralized logging configuration.

All requests, responses, and errors are written to a rotating log file
(trading_bot/logs/trading_bot.log) as well as, optionally, the console.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(_PACKAGE_ROOT, "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

LOGGER_NAME = "trading_bot"


def setup_logging(level=logging.INFO, log_file=LOG_FILE, console=True):
    """
    Configure and return the shared 'trading_bot' logger.

    Safe to call multiple times: handlers are only attached once, so
    repeated calls (e.g. in tests) won't duplicate log lines.
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        logger.setLevel(level)
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=3)
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        # Keep the console quieter than the file log; INFO+ is plenty.
        console_handler.setLevel(max(level, logging.INFO))
        logger.addHandler(console_handler)

    return logger
