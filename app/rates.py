"""Interbank reference rate client with Frankfurter v2, v1 fallback, Decimal math, and TTL cache."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from app.config import (
    HISTORICAL_CACHE_TTL_SECONDS,
    LATEST_CACHE_TTL_SECONDS,
    SUPPORTED_CURRENCY_SET,
)

FRANKFURTER_V2_BASE = "https://api.frankfurter.dev/v2"
FRANKFURTER_V1_BASE = "https://api.frankfurter.dev/v1"


class RateValidationError(ValueError):
    """Raised when currency or date inputs are invalid."""


class RateUpstreamError(RuntimeError):
    """Raised when both Frankfurter v2 and v1 fail to return a valid rate."""


@dataclass(frozen=True, slots=True)
class RateQuote:
    """Normalized interbank reference rate quote."""

    base: str
    quote: str
    requested_date: str
    observation_date: str
    rate: Decimal
    provider: str
    cached: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "base": self.base,
            "quote": self.quote,
            "requested_date": self.requested_date,
            "observation_date": self.observation_date,
            "rate": str(self.rate),
            "provider": self.provider,
            "cached": self.cached,
        }


class TTLCache:
    """Thread-safe in-memory TTL cache for FX reference rates."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._store: dict[tuple[str, str, str], tuple[float, RateQuote]] = {}

    def get(self, key: tuple[str, str, str]) -> RateQuote | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, quote = entry
            if now >= expires_at:
                del self._store[key]
                return None
            return RateQuote(
                base=quote.base,
                quote=quote.quote,
                requested_date=quote.requested_date,
                observation_date=quote.observation_date,
                rate=quote.rate,
                provider=quote.provider,
                cached=True,
            )

    def set(self, key: tuple[str, str, str], quote: RateQuote, ttl_seconds: int) -> None:
        expires_at = time.monotonic() + ttl_seconds
        with self._lock:
            self._store[key] = (expires_at, quote)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


rate_cache = TTLCache()


def validate_currency(code: str, field_name: str = "currency") -> str:
    """Validate and normalize an ISO-4217 currency code against the supported list."""
    normalized = code.strip().upper()
    if normalized not in SUPPORTED_CURRENCY_SET:
        raise RateValidationError(f"Unsupported {field_name}: {code!r}")
    return normalized


def normalize_rate_date(rate_date: str | None) -> str:
    """Validate optional YYYY-MM-DD date string or return 'latest'."""
    if rate_date is None or not rate_date.strip() or rate_date.strip().lower() == "latest":
        return "latest"
    cleaned = rate_date.strip()
    try:
        parsed = date.fromisoformat(cleaned)
    except ValueError as exc:
        raise RateValidationError(f"Invalid date format (expected YYYY-MM-DD): {rate_date!r}") from exc
    return parsed.isoformat()


def _ttl_for_date(normalized_date: str) -> int:
    today_iso = datetime.now(timezone.utc).date().isoformat()
    if normalized_date == "latest" or normalized_date >= today_iso:
        return LATEST_CACHE_TTL_SECONDS
    return HISTORICAL_CACHE_TTL_SECONDS


def _parse_decimal(raw_value: Any) -> Decimal:
    try:
        val = raw_value if isinstance(raw_value, Decimal) else Decimal(str(raw_value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise RateUpstreamError(f"Invalid numeric rate from upstream: {raw_value!r}") from exc
    if val <= 0:
        raise RateUpstreamError(f"Non-positive rate from upstream: {val}")
    return val


async def _query_frankfurter_v2(
    client: httpx.AsyncClient,
    base: str,
    quote: str,
    normalized_date: str,
) -> RateQuote:
    url = f"{FRANKFURTER_V2_BASE}/rate/{base}/{quote}"
    params = {"date": normalized_date} if normalized_date != "latest" else None
    resp = await client.get(url, params=params)
    resp.raise_for_status()
    payload = json.loads(resp.text, parse_float=Decimal)
    if not isinstance(payload, dict) or "rate" not in payload:
        raise RateUpstreamError("Malformed Frankfurter v2 response")
    rate = _parse_decimal(payload["rate"])
    obs_date = str(payload.get("date") or normalized_date)
    return RateQuote(
        base=base,
        quote=quote,
        requested_date=normalized_date,
        observation_date=obs_date,
        rate=rate,
        provider="frankfurter-v2",
        cached=False,
    )


async def _query_frankfurter_v1(
    client: httpx.AsyncClient,
    base: str,
    quote: str,
    normalized_date: str,
) -> RateQuote:
    url = f"{FRANKFURTER_V1_BASE}/{normalized_date}"
    resp = await client.get(url, params={"base": base, "symbols": quote})
    resp.raise_for_status()
    payload = json.loads(resp.text, parse_float=Decimal)
    if not isinstance(payload, dict) or "rates" not in payload or quote not in payload["rates"]:
        raise RateUpstreamError("Malformed Frankfurter v1 response")
    rate = _parse_decimal(payload["rates"][quote])
    obs_date = str(payload.get("date") or normalized_date)
    return RateQuote(
        base=base,
        quote=quote,
        requested_date=normalized_date,
        observation_date=obs_date,
        rate=rate,
        provider="frankfurter-v1-fallback",
        cached=False,
    )


async def fetch_rate(
    base: str,
    quote: str,
    rate_date: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> RateQuote:
    """Fetch a reference rate with TTL caching, Frankfurter v2 primary, and v1 fallback."""
    norm_base = validate_currency(base, "base")
    norm_quote = validate_currency(quote, "quote")
    norm_date = normalize_rate_date(rate_date)

    if norm_base == norm_quote:
        today_iso = datetime.now(timezone.utc).date().isoformat()
        return RateQuote(
            base=norm_base,
            quote=norm_quote,
            requested_date=norm_date,
            observation_date=today_iso if norm_date == "latest" else norm_date,
            rate=Decimal("1"),
            provider="identity",
            cached=False,
        )

    cache_key = (norm_date, norm_base, norm_quote)
    cached = rate_cache.get(cache_key)
    if cached is not None:
        return cached

    owns_client = client is None
    if owns_client:
        client = httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "I4BC-FX-Audit/1.0"})

    try:
        try:
            result = await _query_frankfurter_v2(client, norm_base, norm_quote, norm_date)
        except Exception as v2_exc:
            try:
                result = await _query_frankfurter_v1(client, norm_base, norm_quote, norm_date)
            except Exception as v1_exc:
                raise RateUpstreamError(
                    f"Failed to fetch {norm_base}/{norm_quote} ({norm_date}) from Frankfurter v2 ({v2_exc}) and v1 ({v1_exc})"
                ) from v1_exc
    finally:
        if owns_client:
            await client.aclose()

    rate_cache.set(cache_key, result, _ttl_for_date(norm_date))
    return result


async def fetch_rates_batch(
    items: list[tuple[str | None, str, str]],
) -> list[RateQuote]:
    """Fetch multiple unique (date, base, quote) tuples concurrently."""
    semaphore = asyncio.Semaphore(8)
    async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "I4BC-FX-Audit/1.0"}) as client:

        async def _one(rate_date: str | None, base: str, quote: str) -> RateQuote:
            async with semaphore:
                return await fetch_rate(base=base, quote=quote, rate_date=rate_date, client=client)

        return await asyncio.gather(*(_one(d, b, q) for d, b, q in items))
