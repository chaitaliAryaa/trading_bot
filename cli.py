#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Real testnet (requires valid API keys):
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.01 --price 3500

  # Mock / simulation mode (no API keys needed):
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001 --mock
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 87000 --mock
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --price 82000 --mock
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import validate_all

load_dotenv()
logger = setup_logger("cli")

BANNER = """
╔══════════════════════════════════════════════════╗
║   Binance USDT-M Futures Testnet — Trading Bot   ║
╚══════════════════════════════════════════════════╝
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance USDT-M Futures Testnet — simplified trading bot",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--symbol",   required=True, help="e.g. BTCUSDT")
    parser.add_argument("--side",     required=True, choices=["BUY", "SELL"])
    parser.add_argument("--type",     dest="order_type", required=True,
                        choices=["MARKET", "LIMIT", "STOP_MARKET"])
    parser.add_argument("--quantity", required=True, type=float)
    parser.add_argument("--price",    type=float, default=None,
                        help="Required for LIMIT and STOP_MARKET orders.")
    parser.add_argument("--api-key",    default=None)
    parser.add_argument("--api-secret", default=None)
    parser.add_argument("--mock", action="store_true",
                        help="Run in simulation mode — no real API calls. "
                             "Used when Binance Testnet key generation is unavailable.")
    return parser


def get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    api_key    = args.api_key    or os.getenv("BINANCE_TESTNET_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_TESTNET_API_SECRET", "")
    if not args.mock and (not api_key or not api_secret):
        logger.error("Missing API credentials.")
        print(
            "\n❌  API credentials not found.\n"
            "    Set BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET in .env\n"
            "    or use --mock flag to run in simulation mode.\n"
        )
        sys.exit(1)
    # In mock mode placeholders are fine
    return api_key or "MOCK_KEY", api_secret or "MOCK_SECRET"


def main() -> None:
    print(BANNER)
    parser = build_parser()
    args   = parser.parse_args()

    if args.mock:
        print("  ⚠️   MOCK MODE — simulating API responses (no real orders placed)\n")
        logger.info("Running in MOCK MODE.")

    logger.info(
        "CLI invoked: symbol=%s side=%s type=%s qty=%s price=%s mock=%s",
        args.symbol, args.side, args.order_type, args.quantity, args.price, args.mock,
    )

    try:
        params = validate_all(
            symbol=args.symbol, side=args.side, order_type=args.order_type,
            quantity=args.quantity, price=args.price,
        )
    except ValueError as exc:
        print(f"\n❌  Validation error: {exc}\n")
        logger.error("Validation error: %s", exc)
        sys.exit(1)

    api_key, api_secret = get_credentials(args)

    client = BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        mock=args.mock,
    )

    result = place_order(
        client=client,
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["type"],
        quantity=params["quantity"],
        price=params["price"]      if params["type"] == "LIMIT"       else None,
        stop_price=params["price"] if params["type"] == "STOP_MARKET" else None,
    )

    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
