(() => {
  "use strict";

  const CURRENCIES = [
    "USD", "EUR", "GBP", "CAD", "AUD", "CHF", "JPY", "MXN", "BRL",
    "SGD", "HKD", "NZD", "PLN", "SEK", "NOK", "DKK", "CNY", "INR",
  ];

  let benchmarkSpreadPct = 0.35;
  let inputMode = "total"; // "total" | "rate"

  const $ = (id) => document.getElementById(id);

  function fmtMoney(val, currency = "USD") {
    if (!Number.isFinite(val)) return "—";
    try {
      return new Intl.NumberFormat("en-US", {
        style: "currency",
        currency,
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(val);
    } catch {
      return `${val.toFixed(2)} ${currency}`;
    }
  }

  function fmtRate(val) {
    if (!Number.isFinite(val)) return "—";
    return val.toFixed(5);
  }

  function populateCurrencySelect(selectEl, defaultVal) {
    selectEl.innerHTML = "";
    for (const code of CURRENCIES) {
      const opt = document.createElement("option");
      opt.value = code;
      opt.textContent = code;
      if (code === defaultVal) opt.selected = true;
      selectEl.appendChild(opt);
    }
  }

  function latestBusinessDateIso() {
    const d = new Date();
    const day = d.getUTCDay();
    if (day === 0) d.setUTCDate(d.getUTCDate() - 2);
    else if (day === 6) d.setUTCDate(d.getUTCDate() - 1);
    return d.toISOString().slice(0, 10);
  }

  function setInputMode(mode) {
    inputMode = mode;
    $("mode-total-btn").classList.toggle("active", mode === "total");
    $("mode-rate-btn").classList.toggle("active", mode === "rate");
    $("wrap-total-paid").classList.toggle("hidden", mode !== "total");
    $("wrap-bank-rate").classList.toggle("hidden", mode !== "rate");
  }

  function updateDynamicLabels() {
    const base = $("single-base").value;
    const quote = $("single-quote").value;
    $("lbl-foreign-amount").textContent = `Supplier Invoice Amount (${quote})`;
    $("lbl-total-paid").textContent = `Total Paid in ${base} (incl. wire fee)`;
    $("lbl-bank-rate").textContent = `Bank Quoted Rate (1 ${base} = X ${quote})`;
  }

  async function loadConfig() {
    try {
      const resp = await fetch("/api/config");
      if (!resp.ok) return;
      const cfg = await resp.json();
      if (cfg.benchmark_spread_pct) {
        const parsed = parseFloat(cfg.benchmark_spread_pct);
        if (Number.isFinite(parsed)) benchmarkSpreadPct = parsed;
      }
      const partnerIds = ["airwallex", "corpay", "wise", "xe", "payset"];
      let visiblePartners = 0;
      if (cfg.partners) {
        partnerIds.forEach((key) => {
          const card = $(`card-${key}`);
          const link = $(`partner-${key}`);
          const url = (cfg.partners[key] || "").trim();
          if (card && link && url) {
            link.href = url;
            card.classList.remove("hidden");
            visiblePartners += 1;
          } else if (card) {
            card.classList.add("hidden");
          }
        });
      }
      const partnerSection = $("partner-section");
      if (partnerSection) {
        partnerSection.classList.toggle("hidden", visiblePartners === 0);
      }
      $("out-benchmark-note").textContent = `Illustrative estimate vs. ${benchmarkSpreadPct.toFixed(2)}% specialist B2B FX desk`;
    } catch {
      // Keep safe defaults
    }
  }

  async function runSingleAudit() {
    const base = $("single-base").value;
    const quote = $("single-quote").value;
    const dateVal = $("single-date").value || "";
    const foreignAmount = parseFloat($("single-foreign-amount").value);
    const wireFee = parseFloat($("single-wire-fee").value || "0");
    const freq = parseInt($("single-freq").value, 10) || 12;

    if (!Number.isFinite(foreignAmount) || foreignAmount <= 0) {
      $("single-status").textContent = "Enter a valid positive supplier invoice amount.";
      return;
    }
    if (!Number.isFinite(wireFee) || wireFee < 0) {
      $("single-status").textContent = "Wire fee must be zero or positive.";
      return;
    }

    $("single-status").textContent = `Fetching ${base}/${quote} reference rate...`;
    $("btn-run-single").disabled = true;

    try {
      const params = new URLSearchParams({ base, quote });
      if (dateVal) params.set("date", dateVal);
      const resp = await fetch(`/api/rate?${params.toString()}`);
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "Failed to fetch reference rate");
      }

      const midRate = parseFloat(data.rate);
      const midCostHome = foreignAmount / midRate;

      let fxPaidHome;
      let impliedBankRate;
      if (inputMode === "total") {
        const totalPaid = parseFloat($("single-total-paid").value);
        if (!Number.isFinite(totalPaid) || totalPaid <= wireFee) {
          throw new Error("Total paid must be greater than the explicit wire fee.");
        }
        fxPaidHome = totalPaid - wireFee;
        impliedBankRate = foreignAmount / fxPaidHome;
      } else {
        const bankRate = parseFloat($("single-bank-rate").value);
        if (!Number.isFinite(bankRate) || bankRate <= 0) {
          throw new Error("Enter a valid positive bank exchange rate.");
        }
        impliedBankRate = bankRate;
        fxPaidHome = foreignAmount / impliedBankRate;
      }

      const hiddenMarkupHome = fxPaidHome - midCostHome;
      const markupPct = (hiddenMarkupHome / midCostHome) * 100;
      const markupBps = markupPct * 100;
      const totalCostThisWire = hiddenMarkupHome + wireFee;
      const projectedAnnualLeakage = totalCostThisWire * freq;
      const benchmarkAnnualCost = midCostHome * (benchmarkSpreadPct / 100) * freq;
      const estimatedAnnualSavings = Math.max(0, projectedAnnualLeakage - benchmarkAnnualCost);

      $("out-mid-rate").textContent = `1 ${base} = ${fmtRate(midRate)} ${quote}`;
      $("out-obs-date").textContent = `Observation date: ${data.observation_date} (${data.provider})`;
      $("out-bank-rate").textContent = `1 ${base} = ${fmtRate(impliedBankRate)} ${quote}`;
      $("out-mid-cost").textContent = `Mid-market invoice cost: ${fmtMoney(midCostHome, base)}`;
      $("out-markup").textContent = `${markupPct.toFixed(2)}% (${markupBps.toFixed(0)} bps)`;
      $("out-markup-dollars").textContent = `Hidden spread cost: ${fmtMoney(hiddenMarkupHome, base)}`;
      $("out-total-cost").textContent = fmtMoney(totalCostThisWire, base);
      $("out-annual-leakage").textContent = fmtMoney(projectedAnnualLeakage, base);
      $("out-annual-freq-note").textContent = `Based on ${freq}x / yr`;
      $("out-annual-savings").textContent = fmtMoney(estimatedAnnualSavings, base);

      $("single-status").textContent = `Audited ${base}/${quote} against ${data.observation_date} reference rate.`;
    } catch (err) {
      $("single-status").textContent = `Error: ${err.message}`;
    } finally {
      $("btn-run-single").disabled = false;
    }
  }

  function parseCsv(text) {
    const lines = text
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.length > 0);
    if (lines.length < 2) {
      throw new Error("CSV must contain a header row and at least one data row.");
    }
    const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
    const required = ["date", "from_currency", "to_currency", "foreign_amount", "total_paid_home", "wire_fee"];
    for (const col of required) {
      if (!headers.includes(col)) {
        throw new Error(`Missing required CSV column: ${col}`);
      }
    }
    const idx = Object.fromEntries(required.map((c) => [c, headers.indexOf(c)]));
    const rows = [];
    for (let i = 1; i < lines.length; i++) {
      const parts = lines[i].split(",").map((p) => p.trim());
      if (parts.length < required.length) continue;
      const row = {
        date: parts[idx.date],
        from_currency: parts[idx.from_currency].toUpperCase(),
        to_currency: parts[idx.to_currency].toUpperCase(),
        foreign_amount: parseFloat(parts[idx.foreign_amount]),
        total_paid_home: parseFloat(parts[idx.total_paid_home]),
        wire_fee: parseFloat(parts[idx.wire_fee] || "0"),
      };
      if (
        !row.date ||
        !Number.isFinite(row.foreign_amount) ||
        row.foreign_amount <= 0 ||
        !Number.isFinite(row.total_paid_home) ||
        row.total_paid_home <= row.wire_fee
      ) {
        throw new Error(`Invalid numeric values on CSV row ${i + 1}`);
      }
      rows.push(row);
    }
    if (rows.length === 0) throw new Error("No valid wire rows found in CSV.");
    return rows;
  }

  async function processBatchRows(rows) {
    $("batch-status").textContent = `Fetching reference rates for ${rows.length} wires (amounts stay in browser)...`;

    const uniqueMap = new Map();
    for (const r of rows) {
      const key = `${r.date}|${r.from_currency}|${r.to_currency}`;
      if (!uniqueMap.has(key)) {
        uniqueMap.set(key, { date: r.date, base: r.from_currency, quote: r.to_currency });
      }
    }
    const uniqueItems = Array.from(uniqueMap.values());
    if (uniqueItems.length > 100) {
      $("batch-status").textContent = "Error: Maximum 100 unique (date, base, quote) pairs per batch.";
      return;
    }

    try {
      const resp = await fetch("/api/rates/batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items: uniqueItems }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "Batch rate lookup failed");
      }

      const rateLookup = new Map();
      for (const q of data.rates) {
        rateLookup.set(`${q.requested_date}|${q.base}|${q.quote}`, parseFloat(q.rate));
      }

      let totalVolumeHome = 0;
      let totalHiddenFxCost = 0;
      let totalWireFees = 0;
      let totalBenchmarkCost = 0;
      const tbody = $("batch-table-body");
      tbody.innerHTML = "";

      for (const r of rows) {
        const midRate = rateLookup.get(`${r.date}|${r.from_currency}|${r.to_currency}`);
        if (!midRate) continue;
        const midCostHome = r.foreign_amount / midRate;
        const fxPaidHome = r.total_paid_home - r.wire_fee;
        const impliedRate = r.foreign_amount / fxPaidHome;
        const hiddenSpreadHome = fxPaidHome - midCostHome;
        const totalCostRow = hiddenSpreadHome + r.wire_fee;
        const markupBps = ((fxPaidHome - midCostHome) / midCostHome) * 10000;

        totalVolumeHome += midCostHome;
        totalHiddenFxCost += hiddenSpreadHome;
        totalWireFees += r.wire_fee;
        totalBenchmarkCost += midCostHome * (benchmarkSpreadPct / 100);

        const tr = document.createElement("tr");
        const cells = [
          r.date,
          `${r.from_currency}/${r.to_currency}`,
          r.foreign_amount.toLocaleString("en-US", { maximumFractionDigits: 2 }),
          fmtMoney(r.total_paid_home, r.from_currency),
          fmtMoney(r.wire_fee, r.from_currency),
          fmtRate(midRate),
          fmtRate(impliedRate),
          `${markupBps.toFixed(0)} bps`,
          fmtMoney(totalCostRow, r.from_currency),
        ];
        cells.forEach((text, i) => {
          const td = document.createElement("td");
          td.textContent = text;
          if (i === 7) td.className = markupBps > 50 ? "text-red" : "text-green";
          if (i === 8) td.className = "text-amber";
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      }

      const weightedAvgBps = totalVolumeHome > 0 ? (totalHiddenFxCost / totalVolumeHome) * 10000 : 0;
      const totalCombinedCost = totalHiddenFxCost + totalWireFees;
      const estSavings = Math.max(0, totalCombinedCost - totalBenchmarkCost);

      $("kpi-batch-volume").textContent = fmtMoney(totalVolumeHome, "USD");
      $("kpi-batch-count").textContent = `${rows.length} wires (${uniqueItems.length} unique rate lookups)`;
      $("kpi-batch-bps").textContent = `${weightedAvgBps.toFixed(0)} bps`;
      $("kpi-batch-cost").textContent = fmtMoney(totalCombinedCost, "USD");
      $("kpi-batch-savings").textContent = fmtMoney(estSavings, "USD");

      $("batch-status").textContent = `Audited ${rows.length} wires 100% locally in your browser.`;
    } catch (err) {
      $("batch-status").textContent = `Error: ${err.message}`;
    }
  }

  function loadSampleDataset() {
    const sampleCsv = [
      "date,from_currency,to_currency,foreign_amount,total_paid_home,wire_fee",
      "2026-10-15,USD,EUR,45000,49850,35",
      "2026-10-28,USD,GBP,30000,39420,40",
      "2026-11-05,USD,CAD,65000,48150,35",
      "2026-11-18,USD,EUR,52000,57610,35",
      "2026-12-01,USD,AUD,40000,26890,45",
      "2026-12-10,USD,MXN,450000,23150,35",
    ].join("\n");
    try {
      const rows = parseCsv(sampleCsv);
      processBatchRows(rows);
    } catch (err) {
      $("batch-status").textContent = `Error: ${err.message}`;
    }
  }

  function downloadTemplate() {
    const csv = "date,from_currency,to_currency,foreign_amount,total_paid_home,wire_fee\n2026-12-01,USD,EUR,50000,55250,35\n";
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "i4bc-fx-audit-template.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function switchTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tabName);
    });
    $("panel-single").classList.toggle("active", tabName === "single");
    $("panel-single").classList.toggle("inactive-print", tabName !== "single");
    $("panel-batch").classList.toggle("active", tabName === "batch");
  }

  document.addEventListener("DOMContentLoaded", () => {
    const urlParams = new URLSearchParams(window.location.search);
    const paramBase = (urlParams.get("base") || "USD").toUpperCase();
    const paramQuote = (urlParams.get("quote") || "EUR").toUpperCase();

    populateCurrencySelect($("single-base"), CURRENCIES.includes(paramBase) ? paramBase : "USD");
    populateCurrencySelect($("single-quote"), CURRENCIES.includes(paramQuote) ? paramQuote : "EUR");
    $("single-date").value = latestBusinessDateIso();
    updateDynamicLabels();

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    $("mode-total-btn").addEventListener("click", () => setInputMode("total"));
    $("mode-rate-btn").addEventListener("click", () => setInputMode("rate"));
    $("single-base").addEventListener("change", updateDynamicLabels);
    $("single-quote").addEventListener("change", updateDynamicLabels);
    $("btn-run-single").addEventListener("click", runSingleAudit);

    $("btn-load-sample").addEventListener("click", loadSampleDataset);
    $("btn-download-template").addEventListener("click", downloadTemplate);
    $("btn-print-brief").addEventListener("click", () => window.print());

    const dropzone = $("csv-dropzone");
    const fileInput = $("csv-file-input");
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      const file = e.dataTransfer?.files?.[0];
      if (file) {
        file.text().then((txt) => processBatchRows(parseCsv(txt))).catch((err) => {
          $("batch-status").textContent = `Error: ${err.message}`;
        });
      }
    });
    fileInput.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (file) {
        file.text().then((txt) => processBatchRows(parseCsv(txt))).catch((err) => {
          $("batch-status").textContent = `Error: ${err.message}`;
        });
      }
    });

    loadConfig();
    runSingleAudit();
  });
})();
