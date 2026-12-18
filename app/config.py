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
    """Return configured W-8BEN affiliate partner CTA URLs (unset partners are omitted)."""
    env_map = {
        "airwallex": "PARTNER_AIRWALLEX_URL",
        "corpay": "PARTNER_CORPAY_URL",
        "wise": "PARTNER_WISE_URL",
        "xe": "PARTNER_XE_URL",
        "payset": "PARTNER_PAYSET_URL",
    }
    partners: dict[str, str] = {}
    for key, env_var in env_map.items():
        val = os.getenv(env_var, "").strip()
        if val:
            partners[key] = val
    return partners
