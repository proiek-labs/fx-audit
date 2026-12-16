"""Programmatic SEO pages, sitemap.xml, and robots.txt for I4BC FX Audit."""

from __future__ import annotations

import html
import json
from dataclasses import dataclass

from app.config import SITE_URL


@dataclass(frozen=True, slots=True)
class SeoPage:
    path: str
    title: str
    description: str
    h1: str
    badge: str
    lead: str
    cta_label: str
    cta_query: str
    sections: tuple[tuple[str, str], ...]
    faqs: tuple[tuple[str, str], ...]


SEO_PAGES: dict[str, SeoPage] = {
    "/guide": SeoPage(
        path="/guide",
        title="Complete CFO Guide: How to Audit Hidden Bank Wire FX Markups (2026) | I4BC FX Audit",
        description="Step-by-step 2026 CFO guide to uncovering hidden commercial bank wire FX spreads, calculating basis points (bps) leakage, and benchmarking against mid-market rates.",
        h1="Complete CFO Guide: How to Audit Hidden Bank Wire FX Markups (2026)",
        badge="CFO TREASURY GUIDE",
        lead="Most commercial banks advertise a $25–$45 wire fee while embedding an undisclosed 2.0% to 4.5% spread inside the exchange rate. On $500,000 of annual supplier wires, that silent markup costs $10,000 to $22,500 per year.",
        cta_label="Open Live FX Spread Auditor",
        cta_query="/?base=USD&quote=EUR",
        sections=(
            (
                "1. Why the Wire Fee Is Only the Tip of the Iceberg",
                "When a corporate treasury team sends an international wire in a foreign currency, the bank quote contains two separate charges: the explicit wire transfer fee (typically $25–$50) and the implicit FX spread—the difference between the true interbank mid-market rate and the customer rate applied to your invoice.",
            ),
            (
                "2. The Exact Markup Formula (Percent & Basis Points)",
                "To audit any historical or live wire, compare the bank's implied rate against the European Central Bank / interbank reference rate on the exact settlement date. Markup (%) = ((Implied Bank Cost - Mid-Market Cost) / Mid-Market Cost) × 100. Multiply by 100 to convert percent into basis points (bps), where 100 bps = 1.00%.",
            ),
            (
                "3. How to Run a Zero-Trust CSV Audit Across 12 Months of Wires",
                "Export your past 12 months of international wire confirmations (date, foreign currency amount, total USD debited, and explicit wire fee). Drop the CSV into I4BC FX Audit's Batch Auditor: your invoice amounts and supplier names never leave your browser—only unique date/currency pairs are queried for reference rates.",
            ),
        ),
        faqs=(
            (
                "What is a normal B2B commercial FX spread?",
                "Tier-1 US commercial banks commonly charge 150–400 bps (1.5%–4.0%) on spot wires under $250k. Specialist regulated B2B FX desks typically price major pairs around 20–50 bps (0.20%–0.50%).",
            ),
            (
                "Does I4BC FX Audit upload my company's wire ledger?",
                "No. CSV parsing and all dollar/markup calculations execute 100% client-side in your browser. Only unique (date, base, quote) tuples are sent to fetch public interbank reference rates.",
            ),
        ),
    ),
    "/banks/chase-wire-fx-fee": SeoPage(
        path="/banks/chase-wire-fx-fee",
        title="Chase International Wire FX Spread & Hidden Markup Calculator Guide | I4BC FX Audit",
        description="Audit Chase business international wire FX rates against the true mid-market rate. See how Chase's implied exchange rate markup compares to explicit wire fees.",
        h1="Chase International Wire FX Spread & Hidden Markup Guide",
        badge="BANK AUDIT · CHASE",
        lead="While Chase Business Online often advertises $0 to $40 outgoing international wire fees when sent in foreign currency, the real cost sits in the FX conversion spread applied at execution.",
        cta_label="Audit a Chase USD → EUR Wire",
        cta_query="/?base=USD&quote=EUR",
        sections=(
            (
                "Explicit Wire Fee vs. Implied FX Spread",
                "Sending a wire in USD incurs an explicit fee (often $40–$50) and pushes conversion onto the beneficiary's bank. Sending in EUR, GBP, or CAD via Chase's online portal may waive or reduce the wire fee, but applies Chase's retail/commercial desk rate—frequently 2.0% to 3.5% away from mid-market.",
            ),
            (
                "How to Check Your Chase Wire Confirmation",
                "Locate the 'Foreign Amount', 'USD Equivalent', and 'Exchange Rate' fields on your Chase wire receipt. Enter the settlement date and either the quoted bank rate or total USD debited into I4BC FX Audit to measure the exact basis-point markup.",
            ),
        ),
        faqs=(
            (
                "Why did Chase show a $0 wire fee for a foreign currency wire?",
                "Banks frequently waive the explicit wire fee on foreign-currency wires because the embedded FX spread (often 200–350 bps) generates far more revenue than a $40 flat fee.",
            ),
            (
                "How can SMBs reduce Chase FX wire costs?",
                "Benchmark every wire over $10,000 against a regulated B2B FX specialist (such as Airwallex, Corpay, or OFX) or negotiate a fixed bps spread schedule with your commercial relationship manager.",
            ),
        ),
    ),
    "/banks/bank-of-america-wire-fx-fee": SeoPage(
        path="/banks/bank-of-america-wire-fx-fee",
        title="Bank of America International Wire FX Markup Guide | I4BC FX Audit",
        description="Calculate Bank of America's hidden foreign exchange spread on B2B international wires. Compare BofA's exchange rate against historical mid-market rates.",
        h1="Bank of America International Wire FX Markup Guide",
        badge="BANK AUDIT · BOFA",
        lead="Bank of America CashPro and Business Advantage wire portals quote an all-in customer rate that includes an undisclosed commercial FX spread above the interbank benchmark.",
        cta_label="Audit a BofA USD → GBP Wire",
        cta_query="/?base=USD&quote=GBP",
        sections=(
            (
                "Understanding BofA's Two-Tier Wire Pricing",
                "BofA distinguishes between USD-denominated international wires (explicit fee ~$45) and foreign-currency wires. In foreign-currency mode, the rate locked in CashPro or Business Advantage typically embeds a 1.5% to 4.0% spread depending on tier and pair liquidity.",
            ),
            (
                "Verifying Historical Settlements",
                "Use the Transfer Date selector in I4BC FX Audit to pull the historical Frankfurter/ECB reference rate for the exact value date of your BofA wire and quantify your annual FX leakage.",
            ),
        ),
        faqs=(
            (
                "Is Bank of America's quoted rate the interbank rate?",
                "No. Bank of America's customer FX rate includes a commercial markup over the wholesale interbank rate.",
            ),
            (
                "Can I audit multiple BofA wires at once?",
                "Yes. Export your wire history to CSV and run the Private CSV Batch Audit tab to see your weighted-average markup in basis points across the entire year.",
            ),
        ),
    ),
    "/banks/wells-fargo-wire-fx-fee": SeoPage(
        path="/banks/wells-fargo-wire-fx-fee",
        title="Wells Fargo International Wire FX Spread Guide | I4BC FX Audit",
        description="Measure Wells Fargo Commercial Electronic Office (CEO) and business wire FX markups vs. interbank mid-market rates in seconds.",
        h1="Wells Fargo International Wire FX Spread Guide",
        badge="BANK AUDIT · WELLS FARGO",
        lead="Wells Fargo business wires to European, Canadian, and APAC suppliers often carry both a wire transmission fee and a 200–400 bps FX conversion spread.",
        cta_label="Audit a Wells Fargo USD → CAD Wire",
        cta_query="/?base=USD&quote=CAD",
        sections=(
            (
                "Spotting Hidden Spreads on Wells Fargo CEO Wires",
                "Even when your treasury agreement discounts the explicit wire fee, the FX conversion desk rate applied to non-USD invoices can silently erode 2% to 4% of gross margin on imported inventory or overseas contractors.",
            ),
            (
                "Benchmarking Against 0.35% Institutional Pricing",
                "I4BC FX Audit compares your Wells Fargo implied rate against both the true mid-market reference rate and a 35 bps (0.35%) specialist B2B FX desk benchmark.",
            ),
        ),
        faqs=(
            (
                "How do I calculate bps on a Wells Fargo wire?",
                "Divide your total USD paid (excluding the explicit wire fee) by the foreign amount received to get your implied rate, then compare it to the mid-market rate on the same date.",
            ),
            (
                "Does this tool require my Wells Fargo login?",
                "Never. You only enter public wire numbers or process a CSV locally in your browser.",
            ),
        ),
    ),
    "/pairs/usd-to-eur-business-wire": SeoPage(
        path="/pairs/usd-to-eur-business-wire",
        title="Auditing USD to EUR B2B Supplier Wires | I4BC FX Audit",
        description="Audit USD to EUR supplier wire transfers against ECB/Frankfurter mid-market rates. Uncover hidden bank FX spreads and calculate annual savings.",
        h1="Auditing USD to EUR B2B Supplier Wires",
        badge="FX CORRIDOR · USD / EUR",
        lead="USD/EUR is the most liquid corporate FX corridor in the world—meaning wholesale spreads are fractions of a basis point, yet US banks routinely mark up SMB supplier wires by 150–350 bps.",
        cta_label="Launch USD → EUR Calculator",
        cta_query="/?base=USD&quote=EUR",
        sections=(
            (
                "Why USD/EUR Should Never Cost 3%",
                "Because EUR/USD trades with deep institutional liquidity, specialist B2B payment platforms routinely execute USD-to-EUR supplier settlements within 20–40 bps of mid-market. Paying 250+ bps on a €100,000 European invoice wastes over $2,500 on a single wire.",
            ),
            (
                "Avoiding Double Conversion via SEPA",
                "Always confirm whether your European vendor is invoicing in EUR and whether your bank is routing via SWIFT with intermediary deductions. Using local EUR rails or a multi-currency B2B desk eliminates correspondent lift fees.",
            ),
        ),
        faqs=(
            (
                "What reference rate is used for USD to EUR?",
                "I4BC FX Audit uses Frankfurter API v2, which publishes official European Central Bank (ECB) reference rates for historical and latest business days.",
            ),
            (
                "Should I pay a European supplier in USD or EUR?",
                "Paying a EUR invoice in USD lets the supplier's bank convert at an uncontrolled spread (plus a buffer the supplier adds). Paying in EUR through a low-spread FX desk gives you full rate transparency.",
            ),
        ),
    ),
    "/pairs/usd-to-gbp-business-wire": SeoPage(
        path="/pairs/usd-to-gbp-business-wire",
        title="Auditing USD to GBP B2B Supplier Wires | I4BC FX Audit",
        description="Check your bank's USD to GBP exchange rate markup against true mid-market rates. Free privacy-first B2B wire spread calculator.",
        h1="Auditing USD to GBP B2B Supplier Wires",
        badge="FX CORRIDOR · USD / GBP",
        lead="UK SaaS vendors, legal counsel, and logistics partners commonly invoice in GBP. Auditing your USD/GBP wire rate reveals whether your bank is taking 200+ bps on every settlement.",
        cta_label="Launch USD → GBP Calculator",
        cta_query="/?base=USD&quote=GBP",
        sections=(
            (
                "Watch the Direction of Quote (GBP/USD vs USD/GBP)",
                "Banks often quote GBP in 'American terms' (1 GBP = 1.27 USD) while your accounting ledger records USD-per-GBP or GBP-per-USD. I4BC FX Audit normalizes the quote direction automatically so you never misread a spread.",
            ),
            (
                "Faster Payments vs. SWIFT",
                "Specialist B2B FX providers settle GBP locally via UK Faster Payments or CHAPS, avoiding $15–$30 intermediary SWIFT deductions on top of the FX spread.",
            ),
        ),
        faqs=(
            (
                "How much can an SMB save on USD to GBP wires?",
                "On $250,000/year of UK supplier spend, moving from a 2.5% bank spread to a 0.35% specialist desk saves approximately $5,375 annually.",
            ),
            (
                "Can I audit past 2025 or 2026 GBP wires?",
                "Yes, select any historical business date in the calculator to retrieve the exact reference rate for that day.",
            ),
        ),
    ),
    "/pairs/usd-to-cad-business-wire": SeoPage(
        path="/pairs/usd-to-cad-business-wire",
        title="Auditing USD to CAD B2B Supplier Wires | I4BC FX Audit",
        description="Audit USD to CAD cross-border business wires against mid-market reference rates. Detect hidden bank FX fees on Canadian supplier payments.",
        h1="Auditing USD to CAD B2B Supplier Wires",
        badge="FX CORRIDOR · USD / CAD",
        lead="Cross-border US–Canada trade is high-frequency and often treated as domestic—yet US commercial banks still apply 150–300 bps FX spreads on USD-to-CAD wires.",
        cta_label="Launch USD → CAD Calculator",
        cta_query="/?base=USD&quote=CAD",
        sections=(
            (
                "High-Frequency Canadian Payroll & Vendor Leakage",
                "Companies paying Canadian contractors or freight carriers bi-weekly (26x/yr) or weekly (52x/yr) suffer compounding losses from both $35–$45 wire fees and 2%+ FX spreads.",
            ),
            (
                "Quantify Your Annualized Leakage",
                "Set the Annual Wire Frequency selector to 24x/yr or 52x/yr in I4BC FX Audit to project your full-year FX cost and compare it to a 0.35% institutional desk.",
            ),
        ),
        faqs=(
            (
                "Why do USD/CAD wires still carry high spreads?",
                "Unless negotiated on a treasury schedule, standard business banking portals apply default retail FX tiers even on liquid North American pairs.",
            ),
            (
                "Is USD to CAD supported in CSV Batch Audit?",
                "Yes. Any combination of the 18 supported B2B currencies can be audited together in a single CSV upload.",
            ),
        ),
    ),
}


def render_seo_page(page: SeoPage) -> str:
    canonical = f"{SITE_URL}{page.path}"
    cta_href = page.cta_query

    software_ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "I4BC FX Audit",
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Web",
        "url": canonical,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": "Proiek LLC"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in page.faqs
        ],
    }

    sections_html = "\n".join(
        f"""
        <section class="card">
          <h2>{html.escape(heading)}</h2>
          <p>{html.escape(body)}</p>
        </section>
        """
        for heading, body in page.sections
    )

    faqs_html = "\n".join(
        f"""
        <div class="faq-item">
          <h3>{html.escape(q)}</h3>
          <p>{html.escape(a)}</p>
        </div>
        """
        for q, a in page.faqs
    )

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(page.title)}</title>
  <meta name="description" content="{html.escape(page.description)}" />
  <link rel="canonical" href="{html.escape(canonical)}" />
  <meta property="og:title" content="{html.escape(page.title)}" />
  <meta property="og:description" content="{html.escape(page.description)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{html.escape(canonical)}" />
  <script type="application/ld+json">{json.dumps(software_ld)}</script>
  <script type="application/ld+json">{json.dumps(faq_ld)}</script>
  <style>
    :root {{
      --bg: #090c10;
      --card: #11161d;
      --card-border: #1e2733;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #22d3ee;
      --accent-dim: rgba(34, 211, 238, 0.12);
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      line-height: 1.65;
      padding: 2rem 1rem 4rem;
    }}
    .container {{ max-width: 860px; margin: 0 auto; }}
    header {{
      margin-bottom: 2rem;
      padding-bottom: 1.25rem;
      border-bottom: 1px solid var(--card-border);
    }}
    .topnav {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1rem;
      font-size: 0.9rem;
    }}
    .topnav a {{ color: var(--accent); text-decoration: none; font-weight: 600; }}
    .badge {{
      display: inline-block;
      padding: 0.25rem 0.65rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      font-family: var(--mono);
      background: var(--accent-dim);
      color: var(--accent);
      border: 1px solid rgba(34, 211, 238, 0.3);
      margin-bottom: 0.75rem;
    }}
    h1 {{ margin: 0 0 0.75rem; font-size: 1.8rem; letter-spacing: -0.02em; line-height: 1.25; }}
    .lead {{ color: var(--muted); font-size: 1.05rem; margin: 0 0 1.25rem; }}
    .cta-btn {{
      display: inline-block;
      background: var(--accent);
      color: #061017;
      font-weight: 700;
      text-decoration: none;
      padding: 0.75rem 1.25rem;
      border-radius: 8px;
      font-size: 0.95rem;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 1.35rem 1.5rem;
      margin-bottom: 1.25rem;
    }}
    h2 {{ margin: 0 0 0.5rem; font-size: 1.2rem; color: var(--text); }}
    h3 {{ margin: 0 0 0.35rem; font-size: 1.02rem; color: var(--accent); }}
    p {{ margin: 0; color: var(--muted); }}
    .faq-item {{ padding: 0.85rem 0; border-bottom: 1px solid var(--card-border); }}
    .faq-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
    footer {{
      margin-top: 2.5rem;
      padding-top: 1.25rem;
      border-top: 1px solid var(--card-border);
      color: var(--muted);
      font-size: 0.82rem;
    }}
    footer a {{ color: var(--accent); text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <nav class="topnav">
      <a href="/">← I4BC FX Audit Calculator</a>
      <a href="/guide">CFO FX Guide</a>
    </nav>
    <header>
      <span class="badge">{html.escape(page.badge)}</span>
      <h1>{html.escape(page.h1)}</h1>
      <p class="lead">{html.escape(page.lead)}</p>
      <a class="cta-btn" href="{html.escape(cta_href)}">{html.escape(page.cta_label)} →</a>
    </header>

    {sections_html}

    <section class="card">
      <h2>Frequently Asked Questions</h2>
      {faqs_html}
    </section>

    <footer>
      <p><strong>Compliance Notice:</strong> I4BC FX Audit (Proiek LLC) is informational rate-comparison software focused on commercial spot FX benchmarks. It does not provide financial, hedging, or FX advice and never holds or transmits user funds. Reference rates sourced from Frankfurter API (ECB).</p>
      <p style="margin-top:0.5rem;">
        Guides: <a href="/guide">CFO Guide</a> ·
        <a href="/banks/chase-wire-fx-fee">Chase</a> ·
        <a href="/banks/bank-of-america-wire-fx-fee">Bank of America</a> ·
        <a href="/banks/wells-fargo-wire-fx-fee">Wells Fargo</a> ·
        <a href="/pairs/usd-to-eur-business-wire">USD/EUR</a> ·
        <a href="/pairs/usd-to-gbp-business-wire">USD/GBP</a> ·
        <a href="/pairs/usd-to-cad-business-wire">USD/CAD</a>
      </p>
    </footer>
  </div>
</body>
</html>
"""


def render_sitemap_xml() -> str:
    urls = ["/"] + list(SEO_PAGES.keys())
    entries = "\n".join(
        f"  <url><loc>{html.escape(SITE_URL + path)}</loc><changefreq>weekly</changefreq></url>"
        for path in urls
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""


def render_robots_txt() -> str:
    return f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""
