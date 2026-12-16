"""Configuration and constants for I4BC FX Audit."""

from __future__ import annotations

import os
from decimal import Decimal

SERVICE_NAME = "i4bc-fx-audit"
RATE_PROVIDER_LABEL = "frankfurter-v2"
SITE_URL = os.getenv("SITE_URL", "https://fx.i4bc.com").rstrip("/")

SUPPORTED_CURRENCIES: tuple[str, ...] = (
    "USD",
    "EUR",
    "GBP",
    "CAD",
    "AUD",
    "CHF",
    "JPY",
    "MXN",
    "BRL",
    "SGD",
    "HKD",
    "NZD",
    "PLN",
    "SEK",
    "NOK",
    "DKK",
    "CNY",
    "INR",
)
SUPPORTED_CURRENCY_SET: frozenset[str] = frozenset(SUPPORTED_CURRENCIES)

BENCHMARK_SPREAD_PCT = Decimal("0.35")

MAX_REQUEST_BODY_BYTES = 16 * 1024  # 16 KB
MAX_BATCH_ITEMS = 100

RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "120"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

HISTORICAL_CACHE_TTL_SECONDS = 24 * 60 * 60  # 24h
LATEST_CACHE_TTL_SECONDS = 30 * 60  # 30m


def get_partner_urls() -> dict[str, str]:
    """Return configured regulated FX partner CTA URLs with safe defaults."""
    return {
        "airwallex": os.getenv(
            "PARTNER_AIRWALLEX_URL",
            "https://www.airwallex.com/us/business-account/global-payments",
        ),
        "corpay": os.getenv(
            "PARTNER_CORPAY_URL",
            "https://www.corpay.com/cross-border",
        ),
        "ofx": os.getenv(
            "PARTNER_OFX_URL",
            "https://www.ofx.com/en-us/business/",
        ),
    }
