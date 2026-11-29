/**
 * FDARadar Strict-CSP Browser Client (`/app.js`)
 * Handles single-bar search, live openFDA / cohort API calls, 4-pillar traffic lights,
 * Manski-Rosenbaum table, interactive SVG quarterly FAERS trend chart, and Shareable X PNG card.
 */

import type { AuditApiResponse } from "../live/openfda.ts";

let latestData: AuditApiResponse | null = null;

function byId<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing element #${id}`);
  return el as T;
}

function fmtNum(v: number, digits = 2): string {
  if (!Number.isFinite(v)) return "—";
  return v.toFixed(digits);
}

function fmtPval(p: number): string {
  if (!Number.isFinite(p)) return "1.00";
  if (p < 0.0001) return p.toExponential(1);
  return p.toFixed(4);
}

function setStatus(kind: "hidden" | "loading" | "error", msg = ""): void {
  const el = byId<HTMLDivElement>("statusBanner");
  el.className = "status-banner";
  if (kind === "hidden") {
    el.textContent = "";
    return;
  }
  el.classList.add("show", kind);
  el.textContent = msg;
}

function regimeColor(regime: string): string {
  if (regime === "RED") return "#ef4444";
  if (regime === "ORANGE") return "#f59e0b";
  return "#10b981";
}

function pillarMeta(key: string): { title: string; short: string } {
  switch (key) {
    case "disproportionality_eprocess":
      return { title: "P1 · Disproportionality & E-Process", short: "P1 E-Process" };
    case "notoriety_adjusted_acceleration":
      return { title: "P2 · Weber-Invariant Velocity", short: "P2 Velocity" };
    case "clinical_severity":
      return { title: "P3 · Clinical Severity", short: "P3 Severity" };
    case "regulatory_trial_concordance":
      return { title: "P4 · FDA Recall & Trials", short: "P4 Concordance" };
    default:
      return { title: key, short: key };
  }
}

function renderSvgChart(data: AuditApiResponse): void {
  const container = byId<HTMLDivElement>("chartContainer");
  const subtitle = byId<HTMLSpanElement>("chartSubtitle");
  const legend = byId<HTMLDivElement>("chartLegend");
  const series = data.series;

  if (!series || series.length === 0) {
    container.textContent = "No quarterly FAERS series available.";
    return;
  }

  subtitle.textContent = `${series[0].q} → ${series[series.length - 1].q} (${series.length}Q · ${data.totals.cum_a.toLocaleString()} pair reports)`;

  const W = 680;
  const H = 265;
  const padL = 50;
  const padR = 52;
  const padT = 20;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const maxA = Math.max(1, ...series.map((s) => s.a));
  const thresh = data.eprocess_summary.threshold_log_e;
  const maxLogW = Math.max(thresh * 1.4, 5, ...series.map((s) => Math.max(0, s.run_max_w)));
  // Cap log-wealth visual scale cleanly using log1p compression when huge (e.g. > 30)
  const useLogScale = maxLogW > 25;
  const scaleW = (w: number): number => {
    const c = Math.max(0, w);
    return useLogScale ? Math.log1p(c) : c;
  };
  const maxScaledW = Math.max(scaleW(thresh * 1.4), scaleW(maxLogW));

  const xOf = (i: number): number =>
    series.length === 1 ? padL + plotW / 2 : padL + (i / (series.length - 1)) * plotW;
  const yBar = (a: number): number => padT + plotH - (a / maxA) * (plotH * 0.78);
  const yWealth = (w: number): number => padT + plotH - (scaleW(w) / maxScaledW) * plotH;

  const barW = Math.max(2.5, Math.min(18, (plotW / Math.max(1, series.length)) * 0.58));

  const barsSvg = series
    .map((s, i) => {
      const x = xOf(i) - barW / 2;
      const y = yBar(s.a);
      const h = padT + plotH - y;
      return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(0, h).toFixed(1)}" rx="1.5" fill="rgba(59,130,246,0.38)" />`;
    })
    .join("");

  const pts = series
    .map((s, i) => `${xOf(i).toFixed(1)},${yWealth(s.run_max_w).toFixed(1)}`)
    .join(" ");

  const yThresh = yWealth(thresh);
  let firstTriggerSvg = "";
  if (data.eprocess_summary.first_signal_quarter) {
    const idx = series.findIndex((s) => s.q === data.eprocess_summary.first_signal_quarter);
    if (idx >= 0) {
      const tx = xOf(idx);
      firstTriggerSvg = `
        <line x1="${tx.toFixed(1)}" y1="${padT}" x2="${tx.toFixed(1)}" y2="${padT + plotH}" stroke="#10b981" stroke-width="1.5" stroke-dasharray="4 3" />
        <text x="${Math.min(W - padR - 4, tx + 4).toFixed(1)}" y="${padT + 13}" fill="#34d399" font-size="10" font-family="monospace">E-Proc ${data.eprocess_summary.first_signal_quarter}</text>
      `;
    }
  }

  let fdaEventSvg = "";
  if (data.event_quarter) {
    const idx = series.findIndex((s) => s.q === data.event_quarter);
    if (idx >= 0) {
      const fx = xOf(idx);
      fdaEventSvg = `
        <line x1="${fx.toFixed(1)}" y1="${padT}" x2="${fx.toFixed(1)}" y2="${padT + plotH}" stroke="#ef4444" stroke-width="1.8" stroke-dasharray="3 3" />
        <text x="${Math.max(padL + 4, fx - 72).toFixed(1)}" y="${padT + 26}" fill="#f87171" font-size="10" font-family="monospace">FDA ${data.event_quarter}</text>
      `;
    }
  }

  // Pick 5 evenly spaced x-axis labels
  const tickIdxs = Array.from(
    new Set([
      0,
      Math.floor((series.length - 1) * 0.25),
      Math.floor((series.length - 1) * 0.5),
      Math.floor((series.length - 1) * 0.75),
      series.length - 1,
    ])
  );
  const xTicksSvg = tickIdxs
    .map(
      (i) =>
        `<text x="${xOf(i).toFixed(1)}" y="${H - 10}" text-anchor="middle" fill="#93a3bc" font-size="10" font-family="monospace">${series[i].q}</text>`
    )
    .join("");

  container.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Quarterly FAERS reports and anytime-valid e-process trajectory">
    <line x1="${padL}" y1="${padT + plotH}" x2="${W - padR}" y2="${padT + plotH}" stroke="#232d42" stroke-width="1" />
    <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#232d42" stroke-width="1" />
    ${barsSvg}
    <line x1="${padL}" y1="${yThresh.toFixed(1)}" x2="${W - padR}" y2="${yThresh.toFixed(1)}" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="5 4" />
    <text x="${W - padR + 4}" y="${(yThresh + 3).toFixed(1)}" fill="#fbbf24" font-size="9.5" font-family="monospace">log(1/&alpha;)</text>
    ${firstTriggerSvg}
    ${fdaEventSvg}
    <polyline fill="none" stroke="#14b8a6" stroke-width="2.6" stroke-linejoin="round" points="${pts}" />
    <text x="${padL - 6}" y="${padT + 9}" text-anchor="end" fill="#93c5fd" font-size="9.5" font-family="monospace">${maxA}</text>
    <text x="${padL - 6}" y="${padT + plotH}" text-anchor="end" fill="#93a3bc" font-size="9.5" font-family="monospace">0</text>
    <text x="${W - padR + 4}" y="${padT + 9}" fill="#5eead4" font-size="9.5" font-family="monospace">${fmtNum(maxLogW, 1)}</text>
    ${xTicksSvg}
  </svg>`;

  legend.textContent =
    `Blue bars: Quarterly FAERS reports (a_t)  ·  Teal line: Running max log E-process wealth${useLogScale ? " (log1p scale)" : ""}  ·  Amber dashed: Ville threshold log(1/${data.alpha}) = ${fmtNum(thresh, 2)}`;
}

function drawShareCard(data: AuditApiResponse): void {
  const canvas = byId<HTMLCanvasElement>("shareCanvas");
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const W = 1200;
  const H = 675;
  const a = data.audit;
  const accent = regimeColor(a.regime);

  // Dark institutional background + subtle grid
  ctx.fillStyle = "#080b11";
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "rgba(35,45,66,0.45)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= W; x += 60) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
    ctx.stroke();
  }
  for (let y = 0; y <= H; y += 60) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
  }

  // Left accent bar
  ctx.fillStyle = accent;
  ctx.fillRect(0, 0, 16, H);

  // Top header
  ctx.fillStyle = "#5eead4";
  ctx.font = "bold 20px Menlo, monospace";
  ctx.fillText("FDARADAR · SEQUENTIAL PHARMACOVIGILANCE AUDIT (LEAN 4 VERIFIED)", 52, 58);

  // Drug + Reaction title
  ctx.fillStyle = "#f8fafc";
  ctx.font = "bold 46px -apple-system, BlinkMacSystemFont, Inter, Arial, sans-serif";
  const labelTitle = data.brand && data.brand !== a.drug ? `${a.drug} (${data.brand})` : a.drug;
  ctx.fillText(labelTitle.slice(0, 32), 52, 122);

  ctx.fillStyle = "#93c5fd";
  ctx.font = "bold 23px Menlo, monospace";
  ctx.fillText(`TARGET AE: ${a.reaction.slice(0, 44)}`, 52, 162);

  // Big Score Box on top-right
  ctx.fillStyle = "#101520";
  ctx.strokeStyle = accent;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.roundRect(875, 42, 275, 165, 16);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = accent;
  ctx.font = "bold 68px Menlo, monospace";
  ctx.textAlign = "center";
  ctx.fillText(`${a.sips_score_0_100.toFixed(1)}`, 1012, 125);
  ctx.font = "bold 20px Menlo, monospace";
  ctx.fillText(`SIPS_∞ · ${a.regime}`, 1012, 168);
  ctx.fillStyle = "#93a3bc";
  ctx.font = "15px Menlo, monospace";
  ctx.fillText(`L1 Avg: ${a.lp1_score_0_100.toFixed(1)} / 100`, 1012, 194);
  ctx.textAlign = "left";

  // 4 Pillar cards
  const pillars: Array<[string, number, string]> = [
    ["P1 E-PROCESS", a.pillars.p1_disproportionality * 100, a.pillar_regimes.disproportionality_eprocess],
    ["P2 VELOCITY", a.pillars.p2_acceleration * 100, a.pillar_regimes.notoriety_adjusted_acceleration],
    ["P3 SEVERITY", a.pillars.p3_severity * 100, a.pillar_regimes.clinical_severity],
    ["P4 RECALL/CT", a.pillars.p4_concordance * 100, a.pillar_regimes.regulatory_trial_concordance],
  ];
  const cardW = 258;
  const gap = 22;
  pillars.forEach(([lbl, sc, reg], idx) => {
    const x = 52 + idx * (cardW + gap);
    const y = 228;
    const c = regimeColor(reg);
    ctx.fillStyle = "#101520";
    ctx.strokeStyle = "#232d42";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(x, y, cardW, 132, 12);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = c;
    ctx.fillRect(x, y, cardW, 6);

    ctx.fillStyle = "#93a3bc";
    ctx.font = "bold 16px Menlo, monospace";
    ctx.fillText(lbl, x + 18, y + 36);

    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 40px Menlo, monospace";
    ctx.fillText(`${sc.toFixed(1)}`, x + 18, y + 88);

    ctx.fillStyle = c;
    ctx.font = "bold 16px Menlo, monospace";
    ctx.fillText(reg, x + 165, y + 84);
  });

  // Key stats strip
  ctx.fillStyle = "#101520";
  ctx.strokeStyle = "#232d42";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(52, 386, 1098, 96, 12);
  ctx.fill();
  ctx.stroke();

  const kpis = [
    [`ROR (Obs / Γ=${data.gamma})`, `${fmtNum(a.ror_obs)} / ${fmtNum(a.ror_low_gamma)}`],
    ["Manski Γ* (τ=2)", `${fmtNum(a.gamma_star_ror_tau2)}×`],
    ["Anytime p-val", fmtPval(a.anytime_p_value)],
    ["FAERS Reports", data.totals.cum_a.toLocaleString()],
    [
      "Lead vs FDA",
      data.lead_quarters_vs_fda !== null
        ? `+${data.lead_quarters_vs_fda}Q`
        : a.first_eprocess_quarter ?? "Clean",
    ],
  ];
  kpis.forEach(([k, v], i) => {
    const x = 76 + i * 215;
    ctx.fillStyle = "#93a3bc";
    ctx.font = "14px Menlo, monospace";
    ctx.fillText(k, x, 418);
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 24px Menlo, monospace";
    ctx.fillText(v, x, 456);
  });

  // Mini quarterly sparkline bar strip
  const sx = 52;
  const sy = 508;
  const sw = 1098;
  const sh = 90;
  ctx.fillStyle = "#0a0f18";
  ctx.strokeStyle = "#232d42";
  ctx.beginPath();
  ctx.roundRect(sx, sy, sw, sh, 10);
  ctx.fill();
  ctx.stroke();

  const ser = data.series;
  if (ser.length > 0) {
    const maxA = Math.max(1, ...ser.map((s) => s.a));
    const bw = Math.max(3, (sw - 36) / ser.length - 2);
    ser.forEach((s, i) => {
      const bx = sx + 18 + (i * (sw - 36)) / ser.length;
      const bh = (s.a / maxA) * (sh - 24);
      ctx.fillStyle = s.run_max_w >= data.eprocess_summary.threshold_log_e ? "#ef4444" : "#3b82f6";
      ctx.fillRect(bx, sy + sh - 12 - bh, bw, Math.max(2, bh));
    });
  }

  // Footer watermark
  ctx.fillStyle = "#93a3bc";
  ctx.font = "bold 18px Menlo, monospace";
  ctx.fillText("@SiliconDeskHQ  ·  fda.wallstreetdebug.com  ·  openFDA FAERS + ClinicalTrials.gov v2", 52, 642);
  ctx.fillStyle = "#34d399";
  ctx.textAlign = "right";
  ctx.fillText("48 Lean 4 Theorems · 0 sorry · MIT", W - 52, 642);
  ctx.textAlign = "left";
}

function buildXPostText(data: AuditApiResponse): string {
  const a = data.audit;
  const name = data.brand && data.brand !== a.drug ? `${a.drug} (${data.brand})` : a.drug;
  const leadTxt =
    data.lead_quarters_vs_fda !== null
      ? ` | Lead vs FDA: +${data.lead_quarters_vs_fda}Q`
      : a.first_eprocess_quarter
      ? ` | 1st e-signal: ${a.first_eprocess_quarter}`
      : "";
  const raw =
    `FDARadar Audit: ${name} -> ${a.reaction}\n` +
    `SIPS_inf: ${a.sips_score_0_100.toFixed(1)}/100 (${a.regime}) vs L1 ${a.lp1_score_0_100.toFixed(1)}\n` +
    `ROR: ${fmtNum(a.ror_obs)} (Manski low G=${data.gamma}: ${fmtNum(a.ror_low_gamma)}, G*=${fmtNum(a.gamma_star_ror_tau2)}x)${leadTxt}\n` +
    `Run live: https://fda.wallstreetdebug.com/?drug=${encodeURIComponent(a.drug)}`;
  return raw.slice(0, 279);
}

function renderAudit(data: AuditApiResponse): void {
  latestData = data;
  const a = data.audit;
  const panel = byId<HTMLElement>("resultsPanel");
  panel.classList.add("visible");

  const dial = byId<HTMLDivElement>("scoreDial");
  dial.className = `score-dial ${a.regime}`;
  byId<HTMLDivElement>("scoreNum").textContent = a.sips_score_0_100.toFixed(1);
  const pill = byId<HTMLDivElement>("regimePill");
  pill.className = `regime-pill ${a.regime}`;
  pill.textContent = `${a.regime} · ${pillarMeta(a.dominant_pillar).short}`;

  const titleName = data.brand && data.brand !== a.drug ? `${a.drug} (${data.brand})` : a.drug;
  byId<HTMLDivElement>("drugTitle").textContent = titleName;
  byId<HTMLDivElement>("drugRx").textContent = `MedDRA Preferred Term: ${a.reaction}`;
  byId<HTMLSpanElement>("sourceTag").textContent =
    data.source === "benchmark_cohort_causal"
      ? `VERIFIED COHORT (${data.role.toUpperCase()}) · CUTOFF ${data.eval_end_quarter}`
      : `LIVE openFDA + CLINICALTRIALS.GOV · TO ${data.eval_end_quarter}`;

  const evEl = byId<HTMLDivElement>("eventContext");
  if (data.event_type && data.event_date) {
    evEl.textContent = `Regulatory Context: ${data.event_type} (${data.event_date}) · Class: ${data.therapeutic_class ?? "—"}`;
  } else {
    evEl.textContent = `Surveillance Window: ${data.series[0]?.q ?? "—"} to ${data.eval_end_quarter} (${data.totals.n_quarters} quarters · ${data.totals.cum_a.toLocaleString()} pair reports / ${(data.totals.cum_a + data.totals.cum_b).toLocaleString()} total drug reports)`;
  }

  // KPI cards
  const kpiGrid = byId<HTMLDivElement>("kpiGrid");
  const leadStr =
    data.lead_quarters_vs_fda !== null
      ? `+${data.lead_quarters_vs_fda}Q (${(data.lead_quarters_vs_fda / 4).toFixed(1)} yrs)`
      : a.first_eprocess_quarter ?? "No e-crossing";
  const kpis = [
    {
      k: "ROR (Obs / Γ-Low)",
      v: `${fmtNum(a.ror_obs)} / ${fmtNum(a.ror_low_gamma)}`,
      s: `PRR ${fmtNum(a.prr_obs)} (Low ${fmtNum(a.prr_low_gamma)})`,
    },
    {
      k: "Anytime p-Value",
      v: fmtPval(a.anytime_p_value),
      s: `max log E = ${fmtNum(a.max_log_evalue, 2)} (thr ${fmtNum(data.eprocess_summary.threshold_log_e, 2)})`,
    },
    {
      k: data.event_quarter ? "Lead vs FDA Action" : "1st E-Process Signal",
      v: leadStr,
      s: `Naive ROR: ${data.eprocess_summary.naive_ror_first_quarter ?? "None"} · PRR: ${data.eprocess_summary.naive_prr_first_quarter ?? "None"}`,
    },
    {
      k: "SIPS∞ vs L1 / L2",
      v: `${a.sips_score_0_100.toFixed(1)} vs ${a.lp1_score_0_100.toFixed(1)}`,
      s: `L2 mean: ${a.lp2_score_0_100.toFixed(1)} (minimax prevents dilution)`,
    },
  ];
  kpiGrid.innerHTML = kpis
    .map(
      (item) => `<div class="kpi"><div class="kpi-k">${item.k}</div><div class="kpi-v">${item.v}</div><div class="kpi-s">${item.s}</div></div>`
    )
    .join("");

  // Reaction switcher pills (allows 1-click MedDRA switching on live drugs)
  const rxSw = byId<HTMLDivElement>("rxSwitcher");
  if (data.available_reactions.length > 1) {
    rxSw.innerHTML =
      `<span style="font-size:11.5px;color:#93a3bc;font-family:var(--mono);">Top FAERS AEs:</span>` +
      data.available_reactions
        .map(
          (r) =>
            `<button type="button" class="rx-chip ${r.term === a.reaction ? "active" : ""}" data-rx="${r.term.replace(/"/g, "&quot;")}">${r.term} (${r.count.toLocaleString()})</button>`
        )
        .join("");
    rxSw.querySelectorAll<HTMLButtonElement>(".rx-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const chosen = btn.dataset.rx ?? "";
        byId<HTMLInputElement>("rxInput").value = chosen;
        void runAuditFromUI(true);
      });
    });
  } else {
    rxSw.innerHTML = "";
  }

  // 4 Pillar Traffic-Light Cards
  const pCards = [
    {
      key: "disproportionality_eprocess",
      val: a.pillars.p1_disproportionality * 100,
      reg: a.pillar_regimes.disproportionality_eprocess,
      detail: `E-process ${data.eprocess_summary.signal_detected ? `triggered ${a.first_eprocess_quarter}` : "clean under Γ-null"}; ROR_low(Γ=${data.gamma}) = ${fmtNum(a.ror_low_gamma)}; Breakdown Γ* = ${fmtNum(a.gamma_star_ror_tau2)}×.`,
    },
    {
      key: "notoriety_adjusted_acceleration",
      val: a.pillars.p2_acceleration * 100,
      reg: a.pillar_regimes.notoriety_adjusted_acceleration,
      detail: `Weber-invariant 4Q reaction-share velocity = ${fmtNum(a.share_velocity_ratio)}× (immune to multiplicative brand-wide publicity surges by Theorem 4A).`,
    },
    {
      key: "clinical_severity",
      val: a.pillars.p3_severity * 100,
      reg: a.pillar_regimes.clinical_severity,
      detail: `Death / life-threatening / hospitalization rate = ${(100 * a.severity_rate_pair).toFixed(1)}% on target AE vs ${(100 * a.severity_rate_drug).toFixed(1)}% drug baseline.`,
    },
    {
      key: "regulatory_trial_concordance",
      val: a.pillars.p4_concordance * 100,
      reg: a.pillar_regimes.regulatory_trial_concordance,
      detail: `Systemic/Class I recalls: ${a.class1_recalls} · Routine recalls: ${a.class2_recalls} · Boxed Warning: ${a.has_boxed_warning ? "YES" : "NO"} · Safety-stopped trials: ${a.ct_safety_terminations}.`,
    },
  ];

  byId<HTMLDivElement>("pillarsGrid").innerHTML = pCards
    .map((p) => {
      const m = pillarMeta(p.key);
      const isDom = a.dominant_pillar === p.key;
      return `<div class="pillar-card ${isDom ? "dominant" : ""}">
        <div class="pillar-top">
          <span class="pillar-name">${m.title}</span>
          <span class="regime-pill ${p.reg}" style="margin:0;padding:2px 8px;font-size:10.5px;">${p.reg}</span>
        </div>
        <div class="pillar-score" style="color:${regimeColor(p.reg)}">${p.val.toFixed(1)}<span style="font-size:13px;color:#93a3bc;"> / 100</span></div>
        <div class="bar-track"><div class="bar-fill ${p.reg}" style="width:${Math.min(100, Math.max(2, p.val)).toFixed(1)}%"></div></div>
        <div class="pillar-detail">${p.detail}</div>
      </div>`;
    })
    .join("");

  // Manski-Rosenbaum Sensitivity Table
  byId<HTMLSpanElement>("breakdownBadge").textContent = `Γ*_ROR(2) = ${fmtNum(a.gamma_star_ror_tau2)}× · Unity Γ*_PRR(1) = ${fmtNum(a.gamma_star_prr_unity)}×`;
  byId<HTMLTableSectionElement>("manskiTbody").innerHTML = data.manski_sensitivity_sweep
    .map(
      (row) => `<tr>
        <td><strong>${row.gamma.toFixed(1)}&times;</strong></td>
        <td>${fmtNum(row.ror_low)} &ndash; ${fmtNum(row.ror_high)}</td>
        <td>${fmtNum(row.prr_low)} &ndash; ${fmtNum(row.prr_high)}</td>
        <td style="color:${row.survives_tau2 ? "#f87171" : "#34d399"};font-weight:700;">${row.survives_tau2 ? "SIGNAL" : "SHIELDED"}</td>
      </tr>`
    )
    .join("");

  // ClinicalTrials.gov safety-terminated evidence
  const ctBox = byId<HTMLDivElement>("ctBox");
  if (data.ct_safety_examples.length > 0) {
    ctBox.innerHTML =
      `<div style="font-family:var(--mono);font-size:11px;color:#93a3bc;margin-bottom:6px;text-transform:uppercase;">Safety-Terminated ClinicalTrials.gov Studies (${a.ct_safety_terminations})</div>` +
      data.ct_safety_examples
        .slice(0, 3)
        .map(
          (ex) =>
            `<div style="margin-bottom:5px;padding:6px 8px;background:#0a0f18;border:1px solid #232d42;border-radius:7px;">
              <a href="https://clinicaltrials.gov/study/${encodeURIComponent(ex.nct_id)}" target="_blank" rel="noopener" style="font-family:var(--mono);font-weight:700;">${ex.nct_id}</a>
              <span style="color:#93a3bc;"> (${ex.date || "n/d"}):</span> ${ex.why_stopped.replace(/</g, "&lt;")}
            </div>`
        )
        .join("");
  } else {
    ctBox.innerHTML = `<div style="font-family:var(--mono);font-size:11.5px;color:#93a3bc;">ClinicalTrials.gov: 0 safety/toxicity-terminated trials matched within window.</div>`;
  }

  renderSvgChart(data);
  drawShareCard(data);
}

async function runAuditFromUI(forceLive = false): Promise<void> {
  const drug = byId<HTMLInputElement>("drugInput").value.trim();
  const rx = byId<HTMLInputElement>("rxInput").value.trim();
  const gamma = byId<HTMLInputElement>("gammaSlider").value;
  const btn = byId<HTMLButtonElement>("auditBtn");

  if (!drug) {
    setStatus("error", "Please enter an FDA generic or brand drug name (e.g., Ozempic, Keytruda, Singulair).");
    return;
  }

  btn.disabled = true;
  setStatus(
    "loading",
    `Auditing ${drug.toUpperCase()}${rx ? ` -> ${rx.toUpperCase()}` : ""} (Γ=${gamma}×) across FAERS, FDA Recalls, Labels & ClinicalTrials.gov...`
  );

  try {
    const qs = new URLSearchParams({ drug, gamma });
    if (rx) qs.set("reaction", rx);
    if (forceLive) qs.set("live", "1");
    const resp = await fetch(`/api/audit?${qs.toString()}`);
    const payload = (await resp.json()) as AuditApiResponse & { error?: string };
    if (!resp.ok || payload.error) {
      throw new Error(payload.error || `HTTP ${resp.status}`);
    }
    setStatus("hidden");
    renderAudit(payload);
    // Keep URL shareable without reload
    const cleanUrl = new URL(window.location.href);
    cleanUrl.searchParams.set("drug", payload.resolved_drug);
    cleanUrl.searchParams.set("gamma", gamma);
    if (rx) cleanUrl.searchParams.set("reaction", payload.reaction);
    else cleanUrl.searchParams.delete("reaction");
    window.history.replaceState({}, "", cleanUrl.toString());
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    setStatus("error", `Audit error: ${msg}`);
  } finally {
    btn.disabled = false;
  }
}

function init(): void {
  const form = byId<HTMLFormElement>("auditForm");
  const gammaSlider = byId<HTMLInputElement>("gammaSlider");
  const gammaVal = byId<HTMLSpanElement>("gammaVal");

  gammaSlider.addEventListener("input", () => {
    gammaVal.textContent = `${Number(gammaSlider.value).toFixed(1)}×`;
  });
  gammaSlider.addEventListener("change", () => {
    if (latestData) void runAuditFromUI(false);
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    void runAuditFromUI(false);
  });

  document.querySelectorAll<HTMLButtonElement>(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      byId<HTMLInputElement>("drugInput").value = btn.dataset.drug ?? "OZEMPIC";
      byId<HTMLInputElement>("rxInput").value = "";
      void runAuditFromUI(false);
    });
  });

  byId<HTMLButtonElement>("downloadCardBtn").addEventListener("click", () => {
    if (!latestData) return;
    const canvas = byId<HTMLCanvasElement>("shareCanvas");
    const link = document.createElement("a");
    link.download = `fdaradar_${latestData.audit.drug.toLowerCase()}_audit.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  });

  byId<HTMLButtonElement>("copyPostBtn").addEventListener("click", async () => {
    if (!latestData) return;
    const txt = buildXPostText(latestData);
    await navigator.clipboard.writeText(txt);
    byId<HTMLSpanElement>("copyConfirm").textContent = `Copied (${txt.length} chars)`;
    setTimeout(() => {
      byId<HTMLSpanElement>("copyConfirm").textContent = "";
    }, 2500);
  });

  byId<HTMLButtonElement>("copyLinkBtn").addEventListener("click", async () => {
    await navigator.clipboard.writeText(window.location.href);
    byId<HTMLSpanElement>("copyConfirm").textContent = "Direct audit URL copied";
    setTimeout(() => {
      byId<HTMLSpanElement>("copyConfirm").textContent = "";
    }, 2500);
  });

  // Read URL deep-link params or auto-load default OZEMPIC audit
  const params = new URLSearchParams(window.location.search);
  if (params.get("drug")) byId<HTMLInputElement>("drugInput").value = params.get("drug")!;
  if (params.get("reaction")) byId<HTMLInputElement>("rxInput").value = params.get("reaction")!;
  if (params.get("gamma")) {
    const g = Math.max(1.0, Math.min(3.0, Number(params.get("gamma")) || 1.5));
    gammaSlider.value = g.toFixed(1);
    gammaVal.textContent = `${g.toFixed(1)}×`;
  }
  void runAuditFromUI(false);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
