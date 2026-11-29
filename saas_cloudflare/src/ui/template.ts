/**
 * FDARadar Edge Auditor HTML Template (`fda.wallstreetdebug.com`)
 * Strict CSP: zero inline JS; browser module served exclusively at `/app.js`.
 */

export interface TemplateConfig {
  APP_VERSION: string;
  HUB_URL: string;
  AUDIT_URL: string;
  EVOLVE_URL: string;
  PROOF_URL: string;
  STRIPE_PRO_MONTHLY_URL: string;
  STRIPE_DESK_MONTHLY_URL: string;
  GUMROAD_SUBSCRIBE_URL: string;
  GITHUB_REPO_URL: string;
  PAGES_URL: string;
  ORCID_URL: string;
}

function esc(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function renderFDARadarHtml(cfg: TemplateConfig): string {
  const jsonLd = JSON.stringify({
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: "FDARadar — Sequential Pharmacovigilance & FDA Safety-Signal Auditor",
    applicationCategory: "HealthApplication",
    operatingSystem: "Web, Python CLI",
    url: "https://fda.wallstreetdebug.com/",
    image: "https://fda.wallstreetdebug.com/og-image.png",
    softwareVersion: cfg.APP_VERSION,
    codeRepository: cfg.GITHUB_REPO_URL,
    license: "https://opensource.org/licenses/MIT",
    author: {
      "@type": "Person",
      name: "Fabien Pierret",
      sameAs: [cfg.ORCID_URL, "https://x.com/SiliconDeskHQ"],
    },
    offers: [
      { "@type": "Offer", name: "Free Public Auditor", price: "0", priceCurrency: "USD" },
      { "@type": "Offer", name: "Healthcare Investor Pro", price: "29", priceCurrency: "USD" },
      { "@type": "Offer", name: "Pharma / Quant Desk (5 Seats)", price: "199", priceCurrency: "USD" },
    ],
    description:
      "Anytime-valid sequential FDA FAERS pharmacovigilance & Manski-Rosenbaum notoriety-shielded safety-signal auditor with 4-pillar SIPS-infinity veto and 48 machine-checked Lean 4.36.0 theorems (0 sorry).",
  });

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>FDARadar — Sequential Pharmacovigilance &amp; FDA Safety-Signal Auditor (Lean 4 Verified)</title>
<meta name="description" content="Instant anytime-valid FDA FAERS safety-signal auditor with Manski-Rosenbaum notoriety bounds, 4-pillar Chebyshev minimax veto (SIPS_infty), live openFDA &amp; ClinicalTrials.gov v2 telemetry, and 48 machine-checked Lean 4.36.0 theorems (0 sorry)." />
<link rel="icon" type="image/svg+xml" href="/favicon.svg" />
<link rel="canonical" href="https://fda.wallstreetdebug.com/" />
<link rel="alternate" type="text/plain" title="LLMs AEO Context" href="/llms.txt" />
<meta property="og:title" content="FDARadar — Sequential Pharmacovigilance &amp; FDA Safety-Signal Auditor" />
<meta property="og:description" content="Enter any FDA drug or brand name to compute its 0-100 SIPS_infty Safety Signal Score, 4-pillar traffic lights, Manski-Rosenbaum breakdown point, and quarterly FAERS e-process trajectory." />
<meta property="og:type" content="website" />
<meta property="og:url" content="https://fda.wallstreetdebug.com/" />
<meta property="og:image" content="https://fda.wallstreetdebug.com/og-image.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:site" content="@SiliconDeskHQ" />
<meta name="twitter:creator" content="@SiliconDeskHQ" />
<meta name="twitter:title" content="FDARadar — Sequential Pharmacovigilance &amp; FDA Safety-Signal Auditor" />
<meta name="twitter:description" content="Anytime-valid FAERS e-process &amp; Manski-Rosenbaum notoriety shield over live openFDA. 48 Lean 4.36 theorems (0 sorry), +8.0Q median early warning lead." />
<meta name="twitter:image" content="https://fda.wallstreetdebug.com/og-image.png" />
<script type="application/ld+json">${jsonLd}</script>
<style>
  :root {
    --bg: #080b11;
    --surface: #101520;
    --surface-2: #151c2b;
    --border: #232d42;
    --text: #f3f6fb;
    --muted: #93a3bc;
    --green: #10b981;
    --orange: #f59e0b;
    --red: #ef4444;
    --teal: #14b8a6;
    --blue: #3b82f6;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at 18% 0%, rgba(20,184,166,0.11), transparent 45%),
                radial-gradient(circle at 82% 8%, rgba(59,130,246,0.09), transparent 42%),
                var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    line-height: 1.55;
    min-height: 100vh;
  }
  a { color: #60a5fa; text-decoration: none; }
  a:hover { text-decoration: underline; }
  .wrap { max-width: 1120px; margin: 0 auto; padding: 22px 18px 68px; }
  header {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 12px; padding-bottom: 18px; border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 11px; }
  .brand-mark {
    width: 38px; height: 38px; border-radius: 10px;
    background: linear-gradient(135deg, #0d9488, #2563eb);
    display: grid; place-items: center; font-weight: 900; font-family: var(--mono); color: #fff; font-size: 16px;
  }
  .brand-title { font-size: 18px; font-weight: 800; letter-spacing: -0.02em; }
  .brand-sub { font-size: 12px; color: var(--muted); font-family: var(--mono); }
  .nav-links { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 12.5px; }
  .nav-pill {
    padding: 6px 11px; border-radius: 7px; border: 1px solid var(--border);
    background: var(--surface); color: #d8e2f1; font-weight: 600;
  }
  .nav-pill.cta { background: #0d9488; border-color: #14b8a6; color: #041310; }
  .nav-pill:hover { text-decoration: none; border-color: #3b82f6; }

  .hero { text-align: center; padding: 34px 0 22px; }
  .badge-row { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; margin-bottom: 14px; }
  .badge {
    font-family: var(--mono); font-size: 11px; padding: 4px 10px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--surface); color: #cbd5e1;
  }
  .badge.lean { border-color: rgba(16,185,129,0.5); color: #34d399; background: rgba(16,185,129,0.08); }
  .badge.live { border-color: rgba(59,130,246,0.5); color: #93c5fd; background: rgba(59,130,246,0.08); }
  h1 {
    font-size: clamp(28px, 4.4vw, 46px); line-height: 1.09; font-weight: 900;
    letter-spacing: -0.03em; max-width: 860px; margin: 0 auto 12px;
  }
  h1 span { color: var(--teal); }
  .hero-sub {
    color: var(--muted); max-width: 740px; margin: 0 auto 24px; font-size: 15.5px;
  }

  .search-box {
    max-width: 780px; margin: 0 auto; background: var(--surface);
    border: 1px solid #2c3a54; border-radius: 14px; padding: 10px;
    box-shadow: 0 18px 50px rgba(0,0,0,0.42);
  }
  .search-main { display: flex; gap: 10px; flex-wrap: wrap; }
  .search-input {
    flex: 1; min-width: 240px; background: #0a0f18; border: 1px solid var(--border);
    border-radius: 10px; padding: 14px 16px; color: #fff; font-size: 16px; font-weight: 500;
    outline: none;
  }
  .search-input:focus { border-color: var(--teal); box-shadow: 0 0 0 3px rgba(20,184,166,0.18); }
  .btn-audit {
    padding: 14px 24px; border-radius: 10px; border: none; cursor: pointer;
    background: linear-gradient(135deg, #10b981, #0d9488); color: #03130f;
    font-weight: 800; font-size: 15px; letter-spacing: -0.01em; white-space: nowrap;
  }
  .btn-audit:hover { filter: brightness(1.08); }
  .btn-audit:disabled { opacity: 0.6; cursor: wait; }

  .search-opts {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; padding: 10px 4px 2px; font-size: 12.5px; color: var(--muted);
  }
  .opt-group { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .opt-input {
    background: #0a0f18; border: 1px solid var(--border); border-radius: 7px;
    padding: 5px 9px; color: #e2e8f0; font-size: 12.5px; width: 210px;
  }
  .gamma-slider { accent-color: var(--teal); width: 110px; cursor: pointer; }
  .gamma-val { font-family: var(--mono); color: #5eead4; font-weight: 700; }

  .presets {
    max-width: 920px; margin: 16px auto 0; display: flex; flex-wrap: wrap;
    justify-content: center; gap: 7px;
  }
  .preset-btn {
    border: 1px solid var(--border); background: var(--surface); color: #cbd5e1;
    border-radius: 999px; padding: 6px 12px; font-size: 12px; font-weight: 600;
    cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
  }
  .preset-btn:hover { border-color: var(--teal); color: #fff; }
  .dot { width: 8px; height: 8px; border-radius: 999px; display: inline-block; }
  .dot.red { background: var(--red); }
  .dot.orange { background: var(--orange); }
  .dot.green { background: var(--green); }
  .dot.live { background: var(--blue); }

  .status-banner {
    max-width: 780px; margin: 14px auto 0; padding: 11px 14px; border-radius: 10px;
    font-size: 13.5px; display: none;
  }
  .status-banner.show { display: block; }
  .status-banner.loading { background: rgba(59,130,246,0.12); border: 1px solid rgba(59,130,246,0.4); color: #bfdbfe; }
  .status-banner.error { background: rgba(239,68,68,0.12); border: 1px solid rgba(239,68,68,0.45); color: #fecaca; }

  #resultsPanel { margin-top: 26px; display: none; }
  #resultsPanel.visible { display: block; }

  .score-hero {
    display: grid; grid-template-columns: 235px 1fr; gap: 18px;
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 20px;
  }
  @media (max-width: 760px) { .score-hero { grid-template-columns: 1fr; } }

  .score-dial {
    border-radius: 12px; padding: 18px; text-align: center;
    background: #0a0f18; border: 2px solid var(--border);
    display: flex; flex-direction: column; justify-content: center; align-items: center;
  }
  .score-dial.GREEN { border-color: rgba(16,185,129,0.75); box-shadow: inset 0 0 36px rgba(16,185,129,0.12); }
  .score-dial.ORANGE { border-color: rgba(245,158,11,0.75); box-shadow: inset 0 0 36px rgba(245,158,11,0.12); }
  .score-dial.RED { border-color: rgba(239,68,68,0.85); box-shadow: inset 0 0 36px rgba(239,68,68,0.16); }
  .score-num { font-size: 56px; font-weight: 900; font-family: var(--mono); line-height: 1; }
  .score-dial.GREEN .score-num { color: #34d399; }
  .score-dial.ORANGE .score-num { color: #fbbf24; }
  .score-dial.RED .score-num { color: #f87171; }
  .score-lbl { font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin-top: 6px; font-family: var(--mono); }
  .regime-pill {
    margin-top: 10px; padding: 4px 12px; border-radius: 999px; font-family: var(--mono);
    font-weight: 800; font-size: 12px; letter-spacing: 0.06em;
  }
  .regime-pill.GREEN { background: rgba(16,185,129,0.18); color: #34d399; border: 1px solid rgba(16,185,129,0.5); }
  .regime-pill.ORANGE { background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.5); }
  .regime-pill.RED { background: rgba(239,68,68,0.18); color: #f87171; border: 1px solid rgba(239,68,68,0.55); }

  .meta-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
  .drug-title { font-size: 24px; font-weight: 900; letter-spacing: -0.02em; }
  .drug-rx { color: #5eead4; font-family: var(--mono); font-size: 13.5px; font-weight: 700; margin-top: 2px; }
  .source-tag {
    font-family: var(--mono); font-size: 11px; padding: 3px 9px; border-radius: 6px;
    border: 1px solid var(--border); background: #0b111c; color: #93c5fd;
  }

  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-top: 12px; }
  .kpi {
    background: #0a0f18; border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px;
  }
  .kpi-k { font-size: 11px; color: var(--muted); text-transform: uppercase; font-family: var(--mono); }
  .kpi-v { font-size: 17px; font-weight: 800; font-family: var(--mono); margin-top: 3px; color: #f8fafc; }
  .kpi-s { font-size: 11.5px; color: var(--muted); margin-top: 2px; }

  .rx-switcher { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .rx-chip {
    font-family: var(--mono); font-size: 11px; padding: 4px 9px; border-radius: 6px;
    border: 1px solid var(--border); background: #0a0f18; color: #cbd5e1; cursor: pointer;
  }
  .rx-chip.active, .rx-chip:hover { border-color: var(--teal); color: #5eead4; }

  .pillars-grid {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 16px;
  }
  @media (max-width: 900px) { .pillars-grid { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 540px) { .pillars-grid { grid-template-columns: 1fr; } }

  .pillar-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 13px; padding: 15px;
  }
  .pillar-card.dominant { border-color: rgba(20,184,166,0.75); }
  .pillar-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .pillar-name { font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; color: #cbd5e1; }
  .pillar-score { font-family: var(--mono); font-size: 26px; font-weight: 900; margin-bottom: 6px; }
  .bar-track { height: 7px; border-radius: 999px; background: #0a0f18; overflow: hidden; margin-bottom: 10px; }
  .bar-fill { height: 100%; border-radius: 999px; }
  .bar-fill.GREEN { background: var(--green); }
  .bar-fill.ORANGE { background: var(--orange); }
  .bar-fill.RED { background: var(--red); }
  .pillar-detail { font-size: 12px; color: var(--muted); line-height: 1.45; }

  .two-col { display: grid; grid-template-columns: 1.45fr 1fr; gap: 16px; margin-top: 16px; }
  @media (max-width: 900px) { .two-col { grid-template-columns: 1fr; } }

  .panel {
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 18px;
  }
  .panel h2 {
    font-size: 15px; font-weight: 800; margin-bottom: 10px; display: flex;
    justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
  }
  .chart-wrap { width: 100%; overflow-x: auto; }
  .chart-svg { width: 100%; height: auto; display: block; background: #090d15; border-radius: 10px; border: 1px solid var(--border); }

  table { width: 100%; border-collapse: collapse; font-family: var(--mono); font-size: 12px; }
  th, td { padding: 8px 8px; border-bottom: 1px solid var(--border); text-align: left; }
  th { color: var(--muted); font-size: 11px; text-transform: uppercase; }

  .share-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; align-items: center; }
  .btn-sec {
    padding: 9px 14px; border-radius: 8px; border: 1px solid var(--border);
    background: var(--surface-2); color: #e2e8f0; font-size: 13px; font-weight: 700; cursor: pointer;
  }
  .btn-sec:hover { border-color: var(--teal); color: #fff; }
  .btn-sec.x-btn { background: #111827; border-color: #374151; }
  .x-preview-canvas {
    width: 100%; max-width: 560px; height: auto; border-radius: 10px;
    border: 1px solid var(--border); margin-top: 12px; display: block;
  }

  .section-title { font-size: 18px; font-weight: 800; margin: 36px 0 12px; letter-spacing: -0.01em; }
  .bench-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
  .bench-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 15px; }
  .bench-big { font-family: var(--mono); font-size: 28px; font-weight: 900; color: #34d399; }
  .bench-lbl { font-size: 12.5px; color: var(--muted); margin-top: 4px; }

  .pricing-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 16px; margin-top: 14px; }
  .price-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
  }
  .price-card.pro { border-color: rgba(20,184,166,0.65); }
  .price-tag { font-family: var(--mono); font-size: 32px; font-weight: 900; }
  .price-tag span { font-size: 14px; color: var(--muted); font-weight: 500; }
  .price-list { list-style: none; font-size: 13.5px; color: #cbd5e1; display: grid; gap: 7px; }
  .price-btn {
    display: block; text-align: center; padding: 11px 16px; border-radius: 9px;
    font-weight: 800; font-size: 14px; background: var(--teal); color: #041310;
  }
  .price-btn.desk { background: var(--blue); color: #fff; }
  .price-btn:hover { text-decoration: none; filter: brightness(1.08); }

  footer {
    margin-top: 48px; padding-top: 18px; border-top: 1px solid var(--border);
    font-size: 12px; color: var(--muted); display: grid; gap: 8px;
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="brand-mark">Rx</div>
      <div>
        <div class="brand-title">FDARadar</div>
        <div class="brand-sub">Sequential Pharmacovigilance &amp; Safety-Signal Auditor · v${esc(cfg.APP_VERSION)}</div>
      </div>
    </div>
    <nav class="nav-links">
      <a class="nav-pill" href="${esc(cfg.HUB_URL)}" target="_blank" rel="noopener">WallStreetDebug Hub</a>
      <a class="nav-pill" href="${esc(cfg.GITHUB_REPO_URL)}" target="_blank" rel="noopener">GitHub (MIT)</a>
      <a class="nav-pill" href="${esc(cfg.PAGES_URL)}" target="_blank" rel="noopener">Paper &amp; Lean 4</a>
      <a class="nav-pill" href="/llms.txt" target="_blank" rel="noopener">llms.txt</a>
      <a class="nav-pill cta" href="${esc(cfg.STRIPE_PRO_MONTHLY_URL)}" target="_blank" rel="noopener">Pro \$29/mo</a>
    </nav>
  </header>

  <section class="hero">
    <div class="badge-row">
      <span class="badge lean">LEAN 4.36.0 · 48 THEOREMS · 0 SORRY</span>
      <span class="badge live">LIVE openFDA FAERS + CLINICALTRIALS.GOV v2</span>
      <span class="badge">MANSKI-ROSENBAUM &Gamma;-SHIELD · SIPS<sub>&infin;</sub> VETO</span>
    </div>
    <h1>Detect Real <span>FDA Safety Signals</span> Before the Recall or Black-Box Warning</h1>
    <p class="hero-sub">
      Enter any FDA generic or brand drug name. FDARadar runs an anytime-valid &Gamma;-robust sequential e-process,
      sharp Manski-Rosenbaum notoriety bounds, and a 4-pillar Chebyshev minimax veto (SIPS<sub>&infin;</sub>) over official quarterly FAERS, FDA Recalls, Labels &amp; ClinicalTrials.gov.
    </p>

    <form id="auditForm" class="search-box" autocomplete="off">
      <div class="search-main">
        <input
          id="drugInput"
          class="search-input"
          type="text"
          placeholder="Enter Drug Name or Brand (e.g., Ozempic, Singulair, Valsartan, Keytruda, Eliquis)..."
          value="OZEMPIC"
          aria-label="Enter Drug Name or Brand"
        />
        <button id="auditBtn" class="btn-audit" type="submit">Audit FDA Signal</button>
      </div>
      <div class="search-opts">
        <div class="opt-group">
          <label for="rxInput">Optional MedDRA Reaction:</label>
          <input id="rxInput" class="opt-input" type="text" placeholder="Auto-select top clinical AE" />
        </div>
        <div class="opt-group">
          <label for="gammaSlider">Notoriety Shield &Gamma;:</label>
          <input id="gammaSlider" class="gamma-slider" type="range" min="1.0" max="3.0" step="0.1" value="1.5" />
          <span id="gammaVal" class="gamma-val">1.5&times;</span>
        </div>
      </div>
    </form>

    <div class="presets" id="presetBar">
      <button type="button" class="preset-btn" data-drug="OZEMPIC"><span class="dot red"></span>Ozempic (2026 Watch)</button>
      <button type="button" class="preset-btn" data-drug="PROPECIA"><span class="dot red"></span>Propecia (2026 Watch)</button>
      <button type="button" class="preset-btn" data-drug="SINGULAIR"><span class="dot red"></span>Singulair (+32Q Lead)</button>
      <button type="button" class="preset-btn" data-drug="ACTOS"><span class="dot red"></span>Actos (+27Q Lead)</button>
      <button type="button" class="preset-btn" data-drug="VALSARTAN"><span class="dot red"></span>Valsartan (P4 Recall Veto)</button>
      <button type="button" class="preset-btn" data-drug="INVOKANA"><span class="dot red"></span>Invokana (+8Q Lead)</button>
      <button type="button" class="preset-btn" data-drug="AVANDIA"><span class="dot red"></span>Avandia (MI Warning)</button>
      <button type="button" class="preset-btn" data-drug="LIPITOR"><span class="dot green"></span>Lipitor (Clean Control)</button>
      <button type="button" class="preset-btn" data-drug="SYNTHROID"><span class="dot green"></span>Synthroid (Clean Control)</button>
      <button type="button" class="preset-btn" data-drug="KEYTRUDA"><span class="dot live"></span>Keytruda (Live openFDA)</button>
      <button type="button" class="preset-btn" data-drug="ELIQUIS"><span class="dot live"></span>Eliquis (Live openFDA)</button>
    </div>

    <div id="statusBanner" class="status-banner" role="status"></div>
  </section>

  <main id="resultsPanel">
    <div class="score-hero">
      <div id="scoreDial" class="score-dial RED">
        <div id="scoreNum" class="score-num">--</div>
        <div class="score-lbl">FDA SIPS<sub>&infin;</sub> SCORE / 100</div>
        <div id="regimePill" class="regime-pill RED">LOADING</div>
      </div>
      <div>
        <div class="meta-head">
          <div>
            <div id="drugTitle" class="drug-title">—</div>
            <div id="drugRx" class="drug-rx">—</div>
          </div>
          <span id="sourceTag" class="source-tag">—</span>
        </div>
        <div id="eventContext" style="font-size:13px;color:#cbd5e1;margin-bottom:8px;"></div>
        <div class="kpi-grid" id="kpiGrid"></div>
        <div class="rx-switcher" id="rxSwitcher"></div>
      </div>
    </div>

    <div class="pillars-grid" id="pillarsGrid"></div>

    <div class="two-col">
      <div class="panel">
        <h2>
          <span>Quarterly FAERS Signal &amp; Anytime-Valid E-Process Trajectory</span>
          <span id="chartSubtitle" style="font-family:var(--mono);font-size:11.5px;color:#93a3bc;"></span>
        </h2>
        <div class="chart-wrap" id="chartContainer"></div>
        <div id="chartLegend" style="font-size:11.5px;color:#93a3bc;margin-top:8px;font-family:var(--mono);"></div>
      </div>

      <div class="panel">
        <h2>
          <span>Manski-Rosenbaum Sensitivity Envelope</span>
          <span id="breakdownBadge" style="font-family:var(--mono);font-size:11.5px;color:#5eead4;"></span>
        </h2>
        <table>
          <thead>
            <tr><th>Shield &Gamma;</th><th>ROR<sub>low</sub>&ndash;ROR<sub>high</sub></th><th>PRR<sub>low</sub>&ndash;PRR<sub>high</sub></th><th>&gt;2.0</th></tr>
          </thead>
          <tbody id="manskiTbody"></tbody>
        </table>
        <div id="ctBox" style="margin-top:14px;font-size:12px;color:#cbd5e1;"></div>
      </div>
    </div>

    <div class="panel" style="margin-top:16px;">
      <h2>
        <span>Shareable 𝕏 Safety Signal Card</span>
        <span style="font-family:var(--mono);font-size:11.5px;color:#93a3bc;">1200&times;675 PNG · @SiliconDeskHQ · fda.wallstreetdebug.com</span>
      </h2>
      <div class="share-row">
        <button type="button" id="downloadCardBtn" class="btn-sec">Download PNG Card</button>
        <button type="button" id="copyPostBtn" class="btn-sec x-btn">Copy 𝕏 Post (&le;280 chars)</button>
        <button type="button" id="copyLinkBtn" class="btn-sec">Copy Direct Audit URL</button>
        <span id="copyConfirm" style="font-size:12px;color:#34d399;font-family:var(--mono);"></span>
      </div>
      <canvas id="shareCanvas" class="x-preview-canvas" width="1200" height="675"></canvas>
    </div>
  </main>

  <h2 class="section-title">Verified Real-Data openFDA Benchmark (2004Q1&ndash;2026Q3 · 20 Drug-AE Pairs)</h2>
  <div class="bench-grid">
    <div class="bench-card">
      <div class="bench-big">90.0% vs 30.0%</div>
      <div class="bench-lbl">Historical FDA catalyst recall: <strong>SIPS<sub>&infin;</sub> (9/10)</strong> vs L<sub>1</sub> linear averaging (3/10) &amp; L<sub>2</sub> (5/10), strictly causal pre-action cutoffs.</div>
    </div>
    <div class="bench-card">
      <div class="bench-big">+8.0Q Median</div>
      <div class="bench-lbl">Early warning lead time (<strong>2.0 years</strong> median, <strong>+11.9Q</strong> mean) before FDA Boxed Warnings &amp; Recalls (+32Q Singulair, +27Q Actos, +16Q Cipro).</div>
    </div>
    <div class="bench-card">
      <div class="bench-big">6&times; Fewer False Alarms</div>
      <div class="bench-lbl"><strong>12.5% FPR</strong> (0.0% unconfounded) on matched negative controls vs <strong>75.0%</strong> Naive ROR &amp; BCPNN repeated quarterly peeking.</div>
    </div>
    <div class="bench-card">
      <div class="bench-big">48 Lean 4 Theorems</div>
      <div class="bench-lbl"><strong>0 sorry</strong>, 476 total kernel theorems, standard axioms only, audited by 2 independent agents. 0.000% Weber media-surge distortion.</div>
    </div>
  </div>

  <h2 class="section-title">Healthcare Investor &amp; Pharmacovigilance Plans</h2>
  <div class="pricing-grid">
    <div class="price-card pro">
      <div>
        <div class="badge lean" style="display:inline-block;margin-bottom:8px;">HEALTHCARE INVESTOR PRO</div>
        <div class="price-tag">\$29 <span>/ month</span></div>
        <p style="font-size:13px;color:#93a3bc;margin:8px 0 12px;">For biotech/pharma equity analysts, risk managers, and clinical researchers monitoring FDA catalysts.</p>
        <ul class="price-list">
          <li>&check; Unlimited live openFDA FAERS + ClinicalTrials.gov audits</li>
          <li>&check; Full Manski-Rosenbaum &Gamma;-sensitivity &amp; breakdown curves</li>
          <li>&check; Priority quarterly FDA safety-signal watchlist alerts</li>
          <li>&check; Full access across WallStreetDebug Pro Suite (Audit, Evolve, Proof, FDA)</li>
        </ul>
      </div>
      <a class="price-btn" href="${esc(cfg.STRIPE_PRO_MONTHLY_URL)}" target="_blank" rel="noopener">Subscribe Pro — \$29/mo (Stripe Live)</a>
    </div>
    <div class="price-card">
      <div>
        <div class="badge live" style="display:inline-block;margin-bottom:8px;">PHARMA / QUANT DESK (5 SEATS)</div>
        <div class="price-tag">\$199 <span>/ month</span></div>
        <p style="font-size:13px;color:#93a3bc;margin:8px 0 12px;">For healthcare hedge funds, CRO pharmacovigilance teams, and institutional due-diligence desks.</p>
        <ul class="price-list">
          <li>&check; 5 institutional seats + programmatic JSON API &amp; SHA-256 audit receipts</li>
          <li>&check; Custom drug-portfolio batch screening &amp; Slack/Webhook alerts</li>
          <li>&check; Reproducible Lean 4.36.0 compliance certificate &amp; Python MIT SDK support</li>
          <li>&check; Cross-suite Desk license on WallStreetDebug (Audit, Evolve, Proof, FDA)</li>
        </ul>
      </div>
      <a class="price-btn desk" href="${esc(cfg.STRIPE_DESK_MONTHLY_URL)}" target="_blank" rel="noopener">Subscribe Desk 5 Seats — \$199/mo (Stripe Live)</a>
    </div>
  </div>

  <footer>
    <div>
      <strong>FDARadar</strong> · Author: Fabien Pierret (<a href="${esc(cfg.ORCID_URL)}" target="_blank" rel="noopener">ORCID 0009-0001-1223-2170</a> · <a href="https://x.com/SiliconDeskHQ" target="_blank" rel="noopener">@SiliconDeskHQ</a>) ·
      <a href="${esc(cfg.GITHUB_REPO_URL)}" target="_blank" rel="noopener">GitHub MIT</a> ·
      <a href="${esc(cfg.PAGES_URL)}" target="_blank" rel="noopener">Preprint PDF &amp; Figures</a> ·
      <a href="/llms.txt" target="_blank" rel="noopener">llms.txt</a> ·
      <a href="/sitemap.xml">Sitemap</a> ·
      <a href="${esc(cfg.GUMROAD_SUBSCRIBE_URL)}" target="_blank" rel="noopener">Gumroad Alt</a>
    </div>
    <div>
      WallStreetDebug Ecosystem: <a href="${esc(cfg.HUB_URL)}" target="_blank" rel="noopener">wallstreetdebug.com</a> ·
      <a href="${esc(cfg.AUDIT_URL)}" target="_blank" rel="noopener">audit</a> ·
      <a href="${esc(cfg.EVOLVE_URL)}" target="_blank" rel="noopener">evolve</a> ·
      <a href="${esc(cfg.PROOF_URL)}" target="_blank" rel="noopener">proof</a> ·
      <strong>fda</strong>
    </div>
    <div>
      Data Attribution &amp; Disclaimer: Public regulatory data retrieved from FDA openFDA (https://open.fda.gov, CC0), ClinicalTrials.gov API v2 (U.S. NLM), PubMed/NCBI, and ChEMBL (EMBL-EBI, CC BY-SA 3.0). Do not rely on openFDA to make decisions regarding medical care; FDARadar is an academic research and pharmacovigilance/investor decision-support tool, not medical or investment advice.
    </div>
  </footer>
</div>
<script type="module" src="/app.js"></script>
</body>
</html>`;
}
