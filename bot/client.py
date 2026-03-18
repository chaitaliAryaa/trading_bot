"""
Binance Futures Testnet REST API client.

Uses direct HTTP calls (requests) against the official Testnet base URL.
Handles HMAC-SHA256 request signing, error parsing, and structured logging.

Pass mock=True to run in simulation mode (no real network calls).
This is useful when the Binance Testnet API-key generation endpoint
is unavailable — the bot logic, validation, logging, and output formatting
remain fully exercised.
"""

from __future__ import annotations

import hashlib
import hmac
import random
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logger("client")


class BinanceClientError(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


# ── Mock response builder ─────────────────────────────────────────────────────

def _mock_order_response(symbol: str, side: str, order_type: str,
                          quantity: float, price: Optional[float]) -> dict:
    """Return a simulated Binance order response for dry-run mode."""
    order_id = random.randint(4_000_000_000, 4_999_999_999)
    ts = int(time.time() * 1000)

    # MARKET fills immediately; LIMIT/STOP_MARKET stay NEW
    if order_type == "MARKET":
        status = "FILLED"
        mock_price = price or round(random.uniform(83_000, 86_000), 2)
        exec_qty = str(quantity)
        avg_price = str(mock_price)
    else:
        status = "NEW"
        mock_price = price or 0
        exec_qty = "0"
        avg_price = "0.00"

    return {
        "orderId": order_id,
        "symbol": symbol,
        "status": status,
        "clientOrderId": f"mock_{order_id}",
        "price": str(mock_price),
        "avgPrice": avg_price,
        "origQty": str(quantity),
        "executedQty": exec_qty,
        "cumQty": exec_qty,
        "timeInForce": "GTC",
        "type": order_type,
        "reduceOnly": False,
        "side": side,
        "stopPrice": str(price) if order_type == "STOP_MARKET" else "0",
        "origType": order_type,
        "updateTime": ts,
        "_mock": True,   # clearly tagged so logs are honest
    }


# ── Client ────────────────────────────────────────────────────────────────────

class BinanceFuturesClient:
    """
    Minimal authenticated Binance USDT-M Futures Testnet client.

    Parameters
    ----------
    api_key    : Testnet API key  (ignored in mock mode)
    api_secret : Testnet API secret (ignored in mock mode)
    mock       : If True, simulate API calls instead of hitting the network.
    timeout    : HTTP timeout in seconds.
    """

    def __init__(self, api_key: str, api_secret: str,
                 mock: bool = False, timeout: int = 10):
        self._api_key = api_key
        self._api_secret = api_secret
        self._mock = mock
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})

        mode = "MOCK (simulation)" if mock else "LIVE (testnet)"
        logger.debug("BinanceFuturesClient ready — mode=%s base=%s", mode, BASE_URL)

    # ── Signing ───────────────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        qs = urlencode(params)
        sig = hmac.new(
            self._api_secret.encode(),
            qs.encode(),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = sig
        return params

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    def _post(self, endpoint: str, params: dict) -> dict:
        signed = self._sign(params)
        url = f"{BASE_URL}{endpoint}"
        safe = {k: v for k, v in signed.items() if k != "signature"}
        logger.debug("POST %s | params: %s", url, safe)

        try:
            resp = self._session.post(url, data=signed, timeout=self._timeout)
        except requests.exceptions.Timeout:
            logger.error("Request timed out: POST %s", url)
            raise ConnectionError(f"Request timed out after {self._timeout}s")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise ConnectionError(f"Network error: {exc}") from exc

        logger.debug("Response %s: %s", resp.status_code, resp.text[:500])
        return self._handle_response(resp)

    @staticmethod
    def _handle_response(resp: requests.Response) -> dict:
        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            raise ValueError("Response is not valid JSON")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceClientError(data["code"], data.get("msg", "Unknown error"))

        if not resp.ok:
            raise BinanceClientError(resp.status_code, data.get("msg", resp.text))

        return data

    # ── Public API ────────────────────────────────────────────────────────────

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> dict:
        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s",
            side, order_type, symbol, quantity,
            price or stop_price or "N/A",
        )

        if self._mock:
            logger.info("[MOCK MODE] Simulating order — no real API call made.")
            result = _mock_order_response(
                symbol, side, order_type, quantity, price or stop_price
            )
            logger.info(
                "[MOCK] Order simulated — orderId=%s status=%s",
                result["orderId"], result["status"],
            )
            return result

        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        if order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price
        if reduce_only:
            params["reduceOnly"] = "true"

        result = self._post("/fapi/v1/order", params)
        logger.info("Order placed — orderId=%s status=%s",
                    result.get("orderId"), result.get("status"))
        return result
