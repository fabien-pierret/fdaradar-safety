# FDARadar — Sequential Pharmacovigilance & FDA Safety-Signal Auditor

[![Lean 4.36.0](https://img.shields.io/badge/Lean%204.36.0-48%20Theorems%20%C2%B7%200%20sorry-10b981.svg)](./lean/FDARadarCore.lean)
[![Live Edge App](https://img.shields.io/badge/Live%20App-fda.wallstreetdebug.com-14b8a6.svg)](https://fda.wallstreetdebug.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-3b82f6.svg)](./LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0001--1223--2170-a6ce39.svg)](https://orcid.org/0009-0001-1223-2170)

**Live Edge Auditor:** [https://fda.wallstreetdebug.com](https://fda.wallstreetdebug.com) · **Paper Showcase & Figures:** [https://fabien-pierret.github.io/fdaradar-safety/](https://fabien-pierret.github.io/fdaradar-safety/) · **AEO Manifest:** [`llms.txt`](./llms.txt) · **Preprint PDF:** [`paper_latex/FDARadar_Preprint_Pierret_2026.pdf`](./paper_latex/FDARadar_Preprint_Pierret_2026.pdf)

> **Author:** Fabien Pierret (Independent Researcher · WallStreetDebug · ORCID `0009-0001-1223-2170`)

---

## Executive Summary

Post-marketing pharmacovigilance in the FDA Adverse Event Reporting System (**FAERS**) suffers from three chronic, compounding failure modes that cause billions of dollars in preventable clinical harm and sudden biotech/pharma equity drawdowns:

1. **Quarterly Repeated-Peeking Explosion:** Classical static disproportionality tests (`PRR`, `ROR`, `BCPNN`) assume single-look analysis, inflating Type-I error above **64%** over 20 quarterly looks—and up to **75%–100%** under modest differential reporting notoriety.
2. **Differential Under-Reporting & Weber-Effect Media Surges:** Publicity waves inflate raw adverse-event counts linearly and distort unshielded `ROR`/`PRR` estimators without an explicit partial-identification sensitivity budget $\Gamma \ge 1$.
3. **Composite-Score Dilution of Single-Pillar Crises:** Linear ($L_1$) or quadratic ($L_2$) safety dashboards dilute sudden catastrophic regulatory events (such as Class I / NDMA carcinogen recalls like **Valsartan 2018**) below alert thresholds before spontaneous FAERS counts accumulate.

**FDARadar** resolves all three failure modes with a **48-theorem machine-checked Lean 4.36.0 core** (`0 sorry`, `476` total kernel theorems, standard axioms only), an **MIT Python SDK & CLI** wired directly to live **openFDA** and **ClinicalTrials.gov API v2**, and an instant single-bar edge web application at **[fda.wallstreetdebug.com](https://fda.wallstreetdebug.com)**.

---

## Machine-Checked Lean 4.36.0 Architecture (`lean/FDARadarCore.lean`)

Verified independently by **2 audit agents** (Statement Auditor + Math Fidelity Referee) and enforced by a 4-stage fail-closed verification harness ([`lean/verify_lean.sh`](./lean/verify_lean.sh), including `.olean` `Lean.collectAxioms` inspection):

- **File SHA-256:** `673d3530193b1e7ee60df976bf8c6427fa1347dd0d1e724216983c5b518662df`
- **Theorems:** `48` public theorems (`476` total kernel theorems including private lemmas) · `0 sorry` · `0 warnings` · `0` external dependencies
- **Axioms:** `[propext, Classical.choice, Quot.sound]` exclusively

| Theorem Family | Machine-Checked Mathematical Guarantee (Layer 1) |
| :--- | :--- |
| **Theorem 1A–1C** | `ROR` product-form double invariance; universal `PRR` event-bias distortion identity; sharp Manski–Rosenbaum `ROR` and general 2-parameter $(\Gamma_1,\Gamma_0)$ `PRR` envelopes with `ProbRates ∈ (0,1]^4` attainability; closed-form breakdown points $\Gamma^*_{\text{ROR}}(\tau)$, $\Gamma^*_{\text{PRR}}(\tau)$; **Unity Breakdown Identity** $\Gamma^*_{\text{PRR}}(1) = \text{ROR}_{\text{obs}}$; exact `ROR - PRR` gap. |
| **Theorem 2A–2C** | Odds-scaled composite $\Gamma$-null $p_0(\Gamma; r_0) = \Gamma r_0 / (1 - r_0 + \Gamma r_0)$ (causal Section 1→2 bridge); quarterly binomial-batch mixture supermartingale (`binomExp`); finite-branching adaptive `GeneralETree` optional stopping conservation & exact finite-horizon **Ville inequality** $0 \le \mathbb{P}(\exists t \le T, M_t \ge 1/\alpha) \le \alpha$; naive independent-quarter peeking FWER inflation ($>64\%$ at 20Q). |
| **Theorem 3A–3D** | Global if-and-only-if uniqueness of 4-pillar Chebyshev minimax safety veto $\text{SIPS}_\infty(r) = \max(r_1,r_2,r_3,r_4)$ over $\mathbb{Q}$ and $(0,1)$-normalized scores; universal finite-$p$ $L_p$ power-mean blindness to single-pillar catastrophic crises for every $p \ge 1$ (explicit Bernoulli blind threshold $\tau_p = 1 - \frac{1}{2p}$). |
| **Theorem 4A–4C** | Two-quarter simultaneous double-scaling invariance of reaction-share velocity and `PRR` velocity under multiplicative brand-wide publicity surges $(k_1, k_2 > 0)$, contrasted with exact linear divergence of naive raw-count velocity. |

---

## Reproducible Real-Data openFDA Benchmark (2004Q1–2026Q3)

Evaluated across **8,356 real FAERS reporting days**, **300 ChEMBL drug warnings**, and **20 drug–AE pairs** (10 historical FDA Boxed Warnings / Recalls with strictly causal pre-action cutoffs, 8 matched therapeutic-class negative controls, and 2 live 2026 active watchlists):

| Evaluation Axis | Classical Baselines | **FDARadar (`SIPS_∞` + $\Gamma$-E-Process)** |
| :--- | :--- | :--- |
| **Historical FDA Catalysts (10, causal cutoff)** | $L_1$: **30.0%** (3/10) · $L_2$: **50.0%** (5/10) · Naive PRR: **80.0%** | **90.0% sensitivity (9/10)** · **+8.0Q median** (**+11.9Q mean**) early lead |
| **Matched Negative Controls (8 pairs)** | Naive ROR: **75.0%** FPR · Naive BCPNN: **75.0%** FPR · Naive PRR: **25.0%** FPR | **12.5% FPR (1/8)** (0/7 = **0.0%** unconfounded) — **6× fewer false alarms** |
| **Monte Carlo Peeking (800 reps × 40Q, $\Gamma=1.5$)** | Naive ROR/BCPNN: **100.0%** FWER · Naive PRR: **26.12%** | **0.00% FWER** ($\Gamma=1.5$, $\alpha=0.05$) · **0.25%** at $\Gamma=2.0$ |
| **Weber Media-Surge Stress ($k = 1\dots 10$, real Atorvastatin)** | Raw-count velocity explodes **1.625 → 16.250** (10×) | Share & PRR velocity identically **1.699823** (**0.000% distortion**) |

### Highlighted Early Detections & 2026 Live Watchlists
- **Montelukast (`SINGULAIR` → `SUICIDAL IDEATION`):** Detected **2012Q1**, **+32 quarters (8.0 years)** before the March 2020 FDA Boxed Warning.
- **Pioglitazone (`ACTOS` → `BLADDER CANCER`):** Detected **2004Q3**, **+27 quarters (6.75 years)** before the June 2011 FDA Safety Communication.
- **Ciprofloxacin (`CIPRO` → `TENDON RUPTURE`):** Detected **2004Q3**, **+16 quarters (4.0 years)** before the July 2008 FDA Boxed Warning.
- **Valsartan (`DIOVAN` → `NDMA Recall`):** Caught unilaterally in **2018Q3** via Pillar 4 (`SIPS_∞ = 99.0 RED`), whereas $L_1 = 39.1$ (GREEN) and $L_2 = 53.1$ (ORANGE) missed the crisis.
- **Tofacitinib (`XELJANZ` → `PULMONARY EMBOLISM`, pre-2019Q3):** Honest RCT-first FAERS lag miss (`35.0 GREEN` prior to ORAL Surveillance alert), demonstrating zero post-hoc cherry-picking.
- **2026 Watchlists:** **Semaglutide (`OZEMPIC` → `IMPAIRED GASTRIC EMPTYING`)** (`4,272` reports, $\text{ROR}=107.44$, $\Gamma^*=53.72\times$, `SIPS_∞ = 100.0 RED`) & **Finasteride (`PROPECIA` → `SUICIDAL IDEATION`)** (`1,696` reports, $\text{ROR}=8.35$, `SIPS_∞ = 100.0 RED`).

---

## Quickstart (Python MIT SDK, CLI & Lean 4 Verification)

```bash
git clone https://github.com/fabien-pierret/fdaradar-safety.git
cd fdaradar-safety
pip install -e ".[dev]"

# 1. Verify all 48 public Lean 4.36.0 theorems (0 sorry, 4-stage axiom check)
./lean/verify_lean.sh

# 2. Run Python unit + algebraic-parity test suite
pytest -v

# 3. Audit any FDA drug live via official openFDA + ClinicalTrials.gov v2
fdaradar audit --drug SEMAGLUTIDE --reaction "IMPAIRED GASTRIC EMPTYING" --gamma 1.5

# 4. Run Cloudflare Worker TypeScript <-> Python <-> Lean 4 parity tests (52 checks)
cd saas_cloudflare && npm install && npm run build && npm run typecheck && npm run test
```

### Python Library Example

```python
from fdaradar import ContingencyTable, full_manski_analysis, sips_inf

tbl = ContingencyTable(a=111, b=7394, c=906, d=1163184)
bounds = full_manski_analysis(tbl, gamma1=1.5, gamma0=1.0, tau=2.0)
print(f"ROR={bounds.ror_obs:.2f}, Manski Low(Gamma=1.5)={bounds.ror_low:.2f}, Breakdown Gamma*={bounds.gamma_star_ror_tau2:.2f}")
print(f"Unity Breakdown Identity check: Gamma*_PRR(1)={bounds.gamma_star_prr_unity:.4f} == ROR={bounds.ror_obs:.4f}")
```

---

## Repository Structure

```text
.
├── lean/
│   ├── FDARadarCore.lean          # 48 public (476 total) Lean 4.36.0 theorems, 0 sorry
│   ├── verify_lean.sh             # 4-stage fail-closed verification & .olean axiom audit
│   └── AUDIT_REPORT_2_AGENTS.md   # Independent 2-agent audit log & remediations
├── fdaradar/                      # MIT Python package (core, eprocess, sips, openfda_client, cli)
├── tests/                         # Pytest algebraic parity & parser regression suite
├── data/
│   ├── cohort_manifest.json       # 20-pair drug-AE benchmark specification
│   └── cohort_edge_bundle.json    # Compact real quarterly dataset embedded in edge Worker
├── sim/
│   ├── run_openfda_benchmark.py   # Reproducible benchmark & 300 DPI figure pipeline
│   ├── results/all_experiments.json
│   └── figures/fig1..fig5.png     # 5 publication-grade 300 DPI figures
├── paper_latex/                   # Camera-ready LaTeX preprint + PDF + Zenodo/HAL archive
├── saas_cloudflare/               # Live Cloudflare Worker (https://fda.wallstreetdebug.com)
├── docs_site/                     # GitHub Pages AEO paper & figure showcase
├── docs/                          # Live prior-art verification & formal theory reference
├── lancement_X/                   # 3 validated X launch waves (<=280 chars, 2500x1000 covers)
├── llms.txt                       # Machine-readable AEO context manifest
└── CITATION.cff                   # Academic citation metadata
```

---

## Citation & Data Attribution

If you use FDARadar, its Lean 4 proofs, or the openFDA benchmark in research or risk engineering, please cite [`CITATION.cff`](./CITATION.cff) (Fabien Pierret, 2026, ORCID `0009-0001-1223-2170`).

**Public Data Attribution:** Live pharmacovigilance and clinical trial telemetry are retrieved from the U.S. FDA **openFDA** API ([open.fda.gov](https://open.fda.gov), CC0 — not an FDA-validated clinical tool), **ClinicalTrials.gov API v2** (U.S. National Library of Medicine), **PubMed / NCBI**, and **ChEMBL** (EMBL-EBI, CC BY-SA 3.0). Research and decision-support software only; not medical or investment advice.
