"""FastAPI application for I4BC FX Audit."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import (
    BENCHMARK_SPREAD_PCT,
    MAX_BATCH_ITEMS,
    MAX_REQUEST_BODY_BYTES,
    RATE_LIMIT_REQUESTS,
    RATE_LIMIT_WINDOW_SECONDS,
    RATE_PROVIDER_LABEL,
    SERVICE_NAME,
    SUPPORTED_CURRENCIES,
    get_partner_urls,
)
from app.rates import (
    RateUpstreamError,
    RateValidationError,
    fetch_rate,
    fetch_rates_batch,
    normalize_rate_date,
    validate_currency,
)
from app.seo import SEO_PAGES, render_robots_txt, render_seo_page, render_sitemap_xml

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client IP."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, list[float]] = {}

    def allow(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            timestamps = [ts for ts in self._hits.get(key, []) if ts > cutoff]
            if len(timestamps) >= self.max_requests:
                retry_after = max(1, int(timestamps[0] + self.window_seconds - now) + 1)
                self._hits[key] = timestamps
                return False, retry_after
            timestamps.append(now)
            self._hits[key] = timestamps
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter(
    max_requests=RATE_LIMIT_REQUESTS,
    window_seconds=RATE_LIMIT_WINDOW_SECONDS,
)


def _client_ip(request: Request) -> str:
    cf_ip = request.headers.get("cf-connecting-ip")
    if cf_ip:
        return cf_ip.strip()
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


app = FastAPI(
    title="I4BC FX Audit",
    description="Privacy-first B2B Commercial Spot-FX Spread & Hidden Wire Markup Auditor",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.middleware("http")
async def security_and_limits_middleware(request: Request, call_next):
    # Enforce 16 KB body cap for write methods
    if request.method in {"POST", "PUT", "PATCH"}:
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_REQUEST_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": f"Request body exceeds {MAX_REQUEST_BODY_BYTES} bytes limit."},
                    )
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
        body = await request.body()
        if len(body) > MAX_REQUEST_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": f"Request body exceeds {MAX_REQUEST_BODY_BYTES} bytes limit."},
            )

    # Rate limit API and page routes (exempt /health for container healthchecks)
    if request.url.path != "/health":
        allowed, retry_after = rate_limiter.allow(_client_ip(request))
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry shortly."},
                headers={"Retry-After": str(retry_after)},
            )

    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "font-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


class BatchRateItem(BaseModel):
    date: str | None = Field(default="latest", max_length=16)
    base: str = Field(..., min_length=3, max_length=3)
    quote: str = Field(..., min_length=3, max_length=3)


class BatchRateRequest(BaseModel):
    items: list[BatchRateItem] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "rate_provider": RATE_PROVIDER_LABEL,
    }


@app.get("/api/config")
async def api_config() -> dict[str, object]:
    return {
        "partners": get_partner_urls(),
        "benchmark_spread_pct": str(BENCHMARK_SPREAD_PCT),
        "supported_currencies": list(SUPPORTED_CURRENCIES),
        "privacy_mode": "client-side-only",
    }


@app.get("/api/rate")
async def api_rate(
    base: str = Query(..., min_length=3, max_length=3),
    quote: str = Query(..., min_length=3, max_length=3),
    date: str | None = Query(default=None, max_length=16),
) -> dict[str, object]:
    try:
        quote_obj = await fetch_rate(base=base, quote=quote, rate_date=date)
    except RateValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RateUpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return quote_obj.to_dict()


@app.post("/api/rates/batch")
async def api_rates_batch(payload: BatchRateRequest) -> dict[str, object]:
    unique_tuples: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    try:
        for item in payload.items:
            norm_date = normalize_rate_date(item.date)
            norm_base = validate_currency(item.base, "base")
            norm_quote = validate_currency(item.quote, "quote")
            key = (norm_date, norm_base, norm_quote)
            if key not in seen:
                seen.add(key)
                unique_tuples.append(key)
    except RateValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        quotes = await fetch_rates_batch(unique_tuples)
    except RateUpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "count": len(quotes),
        "rates": [q.to_dict() for q in quotes],
    }


@app.get("/", response_class=FileResponse)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/sitemap.xml")
async def sitemap_xml() -> Response:
    return Response(content=render_sitemap_xml(), media_type="application/xml")


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt() -> PlainTextResponse:
    return PlainTextResponse(content=render_robots_txt())


@app.get("/guide", response_class=HTMLResponse)
async def seo_guide() -> HTMLResponse:
    return HTMLResponse(content=render_seo_page(SEO_PAGES["/guide"]))


@app.get("/banks/{slug}", response_class=HTMLResponse)
async def seo_bank(slug: Literal["chase-wire-fx-fee", "bank-of-america-wire-fx-fee", "wells-fargo-wire-fx-fee"]) -> HTMLResponse:
    return HTMLResponse(content=render_seo_page(SEO_PAGES[f"/banks/{slug}"]))


@app.get("/pairs/{slug}", response_class=HTMLResponse)
async def seo_pair(slug: Literal["usd-to-eur-business-wire", "usd-to-gbp-business-wire", "usd-to-cad-business-wire"]) -> HTMLResponse:
    return HTMLResponse(content=render_seo_page(SEO_PAGES[f"/pairs/{slug}"]))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
