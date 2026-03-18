"""
Order placement logic — sits between the CLI and the raw API client.
Formats requests, prints human-readable summaries, and handles errors gracefully.
"""

from __future__ import annotations

from typing import Optional

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logger

logger = setup_logger("orders")

SEPARATOR = "─" * 60


def _print_request_summary(symbol, side, order_type, quantity, price):
    print(f"\n{SEPARATOR}")
    print("  ORDER REQUEST SUMMARY")
    print(SEPARATOR)
    print(f"  Symbol      : {symbol}")
    print(f"  Side        : {side}")
    print(f"  Order Type  : {order_type}")
    print(f"  Quantity    : {quantity}")
    print(f"  Price       : {price if price else 'MARKET (best available)'}")
    print(f"{SEPARATOR}")


def _print_order_response(data: dict):
    print(f"\n{SEPARATOR}")
    print("  ORDER RESPONSE")
    print(SEPARATOR)
    print(f"  Order ID    : {data.get('orderId', 'N/A')}")
    print(f"  Symbol      : {data.get('symbol', 'N/A')}")
    print(f"  Status      : {data.get('status', 'N/A')}")
    print(f"  Side        : {data.get('side', 'N/A')}")
    print(f"  Type        : {data.get('type', 'N/A')}")
    print(f"  Orig Qty    : {data.get('origQty', 'N/A')}")
    print(f"  Executed Qty: {data.get('executedQty', 'N/A')}")
    avg_price = data.get("avgPrice") or data.get("price", "N/A")
    print(f"  Avg Price   : {avg_price}")
    print(f"  Time        : {data.get('updateTime', 'N/A')}")
    print(SEPARATOR)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> dict | None:
    """
    Orchestrate order placement with rich console output and error handling.

    Returns the raw API response dict on success, or None on failure.
    """
    _print_request_summary(symbol, side, order_type, quantity, price or stop_price)

    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        _print_order_response(response)
        print(f"\n  ✅  SUCCESS — {side} {order_type} order placed on {symbol}!\n")
        logger.info("Order success: %s", response)
        return response

    except BinanceClientError as exc:
        print(f"\n  ❌  BINANCE API ERROR [{exc.code}]: {exc.message}\n")
        logger.error("BinanceClientError: code=%s msg=%s", exc.code, exc.message)

    except ConnectionError as exc:
        print(f"\n  ❌  NETWORK ERROR: {exc}\n")
        logger.error("ConnectionError: %s", exc)

    except Exception as exc:
        print(f"\n  ❌  UNEXPECTED ERROR: {exc}\n")
        logger.exception("Unexpected error during order placement: %s", exc)

    return None
