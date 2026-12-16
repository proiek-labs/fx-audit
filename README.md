# I4BC FX Audit

**Privacy-first B2B Commercial Spot-FX Spread & Hidden Wire Markup Auditor** by Proiek LLC — live at [fx.i4bc.com](https://fx.i4bc.com).

## Why I4BC FX Audit?
Commercial banks frequently advertise a $25–$45 international wire fee while embedding an undisclosed **1.5%–4.5% FX spread** inside the exchange rate. I4BC FX Audit benchmarks your bank's quoted or implied rate against official **Frankfurter API v2** (European Central Bank) interbank reference rates using exact `Decimal` arithmetic.

### Key Features
- **Single Wire FX Audit:** Measure true mid-market rate, implied bank rate, hidden FX markup (% and basis points), total wire cost, projected annual FX leakage, and estimated annual savings vs. a `0.35%` specialist B2B FX desk.
- **100% Client-Side CSV Batch Audit:** Drag-and-drop CSV upload (`date,from_currency,to_currency,foreign_amount,total_paid_home,wire_fee`) processed entirely in the browser. Only unique `(date, base, quote)` tuples are queried via `POST /api/rates/batch` — invoice amounts, supplier names, and bank details never leave your browser.
- **CFO Audit Brief (PDF):** Print-ready `@media print` summary for executive treasury reviews.
- **18 Supported B2B Currencies:** `USD`, `EUR`, `GBP`, `CAD`, `AUD`, `CHF`, `JPY`, `MXN`, `BRL`, `SGD`, `HKD`, `NZD`, `PLN`, `SEK`, `NOK`, `DKK`, `CNY`, `INR`.
- **Hardened FastAPI Backend:** Thread-safe TTL caching (24h historical, 30m latest), Frankfurter v2 with v1 fallback, 16 KB body cap (`413`), sliding-window rate limiting (`429`), strict CSP/security headers, non-root `fxaudit` (`10001:10001`) Docker image, and Zero-Trust Cloudflare Tunnel deployment.

## Architecture
- `app/rates.py` — Frankfurter API v2 client with v1 fallback, `Decimal` JSON parsing, and thread-safe TTL cache.
- `app/main.py` — FastAPI routes (`/health`, `/api/rate`, `/api/rates/batch`, `/api/config`), security headers, 16 KB payload cap, and rate limiter.
- `app/seo.py` — Programmatic CFO & bank/corridor SEO guides (`/guide`, `/banks/*`, `/pairs/*`), `/sitemap.xml`, and `/robots.txt`.
- `static/index.html` & `static/app.js` — Dark slate/cyan institutional UI and client-side CSV batch engine.

## Local Development & Testing
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```

## Docker Deployment
```bash
cp .env.example .env
# Set CLOUDFLARE_TUNNEL_TOKEN in .env
docker compose up -d --build
```

## Compliance Notice
I4BC FX Audit (Proiek LLC) is informational rate-comparison software focused on commercial spot FX benchmarks. It does not provide financial, hedging, or FX advice and never holds or transmits user funds.

## License
MIT License — see [LICENSE](LICENSE).
