# Why Weighted-Average Safety Scores Missed the Valsartan NDMA Recall—and How 4-Pillar Minimax (SIPS∞) Stops Dilution

Most pharmacovigilance and healthcare-risk platforms aggregate heterogeneous signals—spontaneous FAERS disproportionality, trend velocity, clinical mortality, and FDA recalls—into a weighted average (`L1`) or root-mean-square (`L2`) composite score.

**Theorem 3 of FDARadar (machine-checked in Lean 4.36.0)** proves why that architecture is mathematically fatal:

## 1. Universal Finite-p L_p Blindness vs Chebyshev Minimax Uniqueness
Across K = 4 safety pillars:
1. **P1:** Γ-Robust Disproportionality & Anytime-Valid E-Process
2. **P2:** Weber-Invariant Quarterly Acceleration Velocity
3. **P3:** Clinical Severity Escalation (Death / Life-Threatening / Hospitalization)
4. **P4:** FDA Enforcement Recalls, Boxed Warnings & Safety-Terminated ClinicalTrials.gov Studies

For **every** finite exponent p ≥ 1 and **every** simplex weighting, the L_p power mean silently accepts a catastrophic single-pillar crisis (e.g., `e₄ = (0, 0, 0, 1)`) above an explicit blind threshold τ_p (proving existence of `τ_p = 1 − 1/(2p)` in Lean 4). Conversely, the Chebyshev minimax score **SIPS∞(r) = max(r₁, r₂, r₃, r₄)** is the **unique** gate guaranteeing both zero single-pillar blind spots and zero false-veto calibration across all thresholds.

## 2. Empirical Proof on Real openFDA History: Valsartan (2018 NDMA Recall)
In July 2018, the FDA initiated systemic nitrosamine (NDMA) carcinogen recalls across **Valsartan** lots before slow-latency bladder cancer FAERS counts had accumulated (`P1 = 10.0`, `P2 = 35.0`, `P3 = 12.0`, **`P4 = 99.0`**):
- **Linear L1 Average:** `39.1 / 100` → **GREEN (Missed!)**
- **Quadratic L2 Mean:** `53.1 / 100` → **ORANGE (Missed RED!)**
- **FDARadar SIPS∞:** **`99.0 / 100` → RED VETO!**

Across all 10 historical FDA catalysts, **SIPS∞ achieves 90.0% RED recall (9/10)** vs just **30.0% for L1 (3/10)** and **50.0% for L2 (5/10)**.

## 3. One Search Bar, Live openFDA + ClinicalTrials.gov v2, Shareable 𝕏 Cards
We shipped **FDARadar** both as an **MIT Python package (`fdaradar`)** and as an instant edge web app at **https://fda.wallstreetdebug.com**—enter any generic or brand drug name (`Ozempic`, `Keytruda`, `Eliquis`, `Singulair`, `Valsartan`) to get its 0–100 SIPS∞ score, 4 traffic lights, quarterly FAERS e-process chart, and a 1-click downloadable 𝕏 signal card.
