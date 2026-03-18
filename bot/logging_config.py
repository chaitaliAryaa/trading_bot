"""
Logging configuration for the Binance Futures Trading Bot.
The root 'trading_bot' logger is configured exactly ONCE; all module
loggers are children of it so there are no duplicate log lines.
"""

import logging
import os
from datetime import datetime

_ROOT = "trading_bot"
_initialised = False


def _init_root(log_dir: str) -> None:
    global _initialised
    if _initialised:
        return
    _initialised = True

    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"trading_bot_{datetime.now().strftime('%Y%m%d')}.log")

    root = logging.getLogger(_ROOT)
    root.setLevel(logging.DEBUG)

    fh = logging.FileHandler(log_file)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(levelname)-8s | %(message)s"))

    root.addHandler(fh)
    root.addHandler(ch)
    root.info("Logger initialised — writing to %s", log_file)


def setup_logger(name: str = "trading_bot", log_dir: str = "logs") -> logging.Logger:
    """Return a child logger under trading_bot.*. Root is configured only once."""
    _init_root(log_dir)
    child_name = name if name == _ROOT else f"{_ROOT}.{name}"
    return logging.getLogger(child_name)
