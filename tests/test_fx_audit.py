"""Comprehensive pytest suite for I4BC FX Audit."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import SlidingWindowRateLimiter, app, rate_limiter
from app.rates import fetch_rate, rate_cache


@pytest.fixture(autouse=True)
def _reset_state():
    rate_cache.clear()
    rate_limiter.reset()
    yield
    rate_cache.clear()
    rate_limiter.reset()


client = TestClient(app)


def _mock_response(status_code: int, text: str) -> httpx.Response:
    req = httpx.Request("GET", "https://api.frankfurter.dev/test")
    return httpx.Response(status_code=status_code, text=text, request=req)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "ok",
        "service": "i4bc-fx-audit",
        "rate_provider": "frankfurter-v2",
    }
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in resp.headers["content-security-policy"]


def test_config_endpoint(monkeypatch):
    monkeypatch.setenv("PARTNER_WISE_URL", "https://wise.com/business")
    monkeypatch.delenv("PARTNER_AIRWALLEX_URL", raising=False)
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert data["benchmark_spread_pct"] == "0.35"
    assert data["privacy_mode"] == "client-side-only"
    assert isinstance(data["partners"], dict)
    assert data["partners"].get("wise") == "https://wise.com/business"
    assert "ofx" not in data["partners"]
    assert "USD" in data["supported_currencies"]
    assert "EUR" in data["supported_currencies"]


@pytest.mark.asyncio
async def test_frankfurter_v2_decimal_precision_and_cache():
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = _mock_response(
        200, '{"date":"2026-12-01","base":"USD","quote":"EUR","rate":0.93042}'
    )

    q1 = await fetch_rate("USD", "EUR", "2026-12-01", client=mock_client)
    assert q1.rate == Decimal("0.93042")
    assert isinstance(q1.rate, Decimal)
    assert q1.provider == "frankfurter-v2"
    assert q1.cached is False

    # Second call should hit TTL cache without calling upstream
    q2 = await fetch_rate("USD", "EUR", "2026-12-01", client=mock_client)
    assert q2.rate == Decimal("0.93042")
    assert q2.cached is True
    assert mock_client.get.call_count == 1


@pytest.mark.asyncio
async def test_frankfurter_v1_fallback_when_v2_fails():
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.side_effect = [
        _mock_response(503, "Service Unavailable"),
        _mock_response(
            200, '{"amount":1.0,"base":"USD","date":"2025-12-01","rates":{"EUR":0.85866}}'
        ),
    ]

    quote = await fetch_rate("USD", "EUR", "2025-12-01", client=mock_client)
    assert quote.rate == Decimal("0.85866")
    assert quote.provider == "frankfurter-v1-fallback"
    assert quote.observation_date == "2025-12-01"
    assert mock_client.get.call_count == 2


def test_markup_and_bps_math_accuracy():
    mid_rate = Decimal("0.93042")
    foreign_amount = Decimal("50000")
    wire_fee = Decimal("35")
    total_paid_home = Decimal("55250")

    mid_cost_home = foreign_amount / mid_rate
    fx_paid_home = total_paid_home - wire_fee
    hidden_markup_home = fx_paid_home - mid_cost_home
    markup_pct = (hidden_markup_home / mid_cost_home) * Decimal("100")
    markup_bps = markup_pct * Decimal("100")

    assert round(mid_cost_home, 2) == Decimal("53739.17")
    assert fx_paid_home == Decimal("55215")
    assert round(hidden_markup_home, 2) == Decimal("1475.83")
    assert round(markup_pct, 2) == Decimal("2.75")
    assert round(markup_bps, 0) == Decimal("275")


def test_api_rate_endpoint_and_validation():
    with patch("app.main.fetch_rate", new_callable=AsyncMock) as mocked:
        from app.rates import RateQuote

        mocked.return_value = RateQuote(
            base="USD",
            quote="EUR",
            requested_date="2026-12-01",
            observation_date="2026-12-01",
            rate=Decimal("0.93042"),
            provider="frankfurter-v2",
            cached=False,
        )
        resp = client.get("/api/rate?date=2026-12-01&base=USD&quote=EUR")
        assert resp.status_code == 200
        assert resp.json()["rate"] == "0.93042"

    bad = client.get("/api/rate?base=XYZ&quote=EUR")
    assert bad.status_code == 400


def test_batch_endpoint_dedup_and_16kb_cap():
    with patch("app.main.fetch_rates_batch", new_callable=AsyncMock) as mocked:
        from app.rates import RateQuote

        mocked.return_value = [
            RateQuote("USD", "EUR", "2026-12-01", "2026-12-01", Decimal("0.93042"), "frankfurter-v2")
        ]
        resp = client.post(
            "/api/rates/batch",
            json={
                "items": [
                    {"date": "2026-12-01", "base": "USD", "quote": "EUR"},
                    {"date": "2026-12-01", "base": "USD", "quote": "EUR"},
                ]
            },
        )
        assert resp.status_code == 200
        assert resp.json()["count"] == 1
        assert mocked.call_args.args[0] == [("2026-12-01", "USD", "EUR")]

    # Exceed 16 KB body cap -> HTTP 413
    oversized_payload = '{"items":[{"date":"2026-12-01","base":"USD","quote":"EUR"}], "pad":"' + ("a" * 17000) + '"}'
    resp_413 = client.post(
        "/api/rates/batch",
        content=oversized_payload,
        headers={"Content-Type": "application/json"},
    )
    assert resp_413.status_code == 413


def test_rate_limiter_returns_429_when_exceeded():
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.allow("1.2.3.4")[0] is True
    assert limiter.allow("1.2.3.4")[0] is True
    allowed, retry = limiter.allow("1.2.3.4")
    assert allowed is False
    assert retry >= 1


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/guide",
        "/banks/chase-wire-fx-fee",
        "/banks/bank-of-america-wire-fx-fee",
        "/banks/wells-fargo-wire-fx-fee",
        "/pairs/usd-to-eur-business-wire",
        "/pairs/usd-to-gbp-business-wire",
        "/pairs/usd-to-cad-business-wire",
    ],
)
def test_seo_and_index_pages_return_200_with_metadata(path: str):
    resp = client.get(path)
    assert resp.status_code == 200
    body = resp.text
    assert "<title>" in body
    assert 'name="description"' in body
    assert 'rel="canonical"' in body
    assert "fx.i4bc.com" in body
    if path != "/":
        assert "application/ld+json" in body
        assert "/?base=" in body


def test_sitemap_and_robots():
    sm = client.get("/sitemap.xml")
    assert sm.status_code == 200
    assert "application/xml" in sm.headers["content-type"]
    assert "https://fx.i4bc.com/guide" in sm.text
    assert "https://fx.i4bc.com/banks/chase-wire-fx-fee" in sm.text
    assert "https://fx.i4bc.com/pairs/usd-to-eur-business-wire" in sm.text

    rb = client.get("/robots.txt")
    assert rb.status_code == 200
    assert "Sitemap: https://fx.i4bc.com/sitemap.xml" in rb.text
