# Standard FDA Safety Screening Cries Wolf on 75% of Clean Drugs—Here Is the Lean 4 Fix

Every quarter, healthcare investors, pharma safety teams, and regulators scan the FDA Adverse Event Reporting System (**FAERS**) using 25-year-old static formulas: **PRR**, **ROR**, and **BCPNN**.

Those formulas were never designed for quarterly continuous monitoring—and under modest differential reporting notoriety, they fail catastrophically.

In **FDARadar**, I formalized and machine-checked in **Lean 4.36.0** (`48` public theorems, `476` total kernel theorems, `0 sorry`, standard kernel axioms only) the first **Γ-robust composite-null anytime-valid e-process** for quarterly FAERS surveillance, benchmarked across **8,356 real FAERS days (2004Q1–2026Q3)** and **20 drug–adverse-event pairs**.

## 1. Why Repeated Quarterly Peeking Breaks PRR, ROR, and BCPNN
Checking a static 95% confidence interval every quarter for 20 quarters inflates Type-I error above **64%** even with zero reporting bias. Add a modest Γ = 1.5× differential notoriety shift and both **Naive ROR** and **Naive BCPNN** collapse to **100.0% family-wise false alarms** across 800 simulated 40-quarter streams—and **75.0% false positives (6/8)** on our real matched therapeutic-class negative controls in openFDA.

## 2. Anytime-Valid E-Processes + Ville's Inequality (Theorem 2)
By betting against the odds-scaled composite null p₀(Γ; r₀) = (Γ · r₀) / (1 − r₀ + Γ · r₀) via a convex mixture of quarterly binomial likelihood ratios safeguarded by a Wilson upper confidence bound, our running wealth M_t satisfies **Ville's inequality**: P(∃ t ≤ T, M_t ≥ 1/α) ≤ α under arbitrary optional stopping.
- **Matched Negative Controls (8 real openFDA pairs):** FDARadar holds **12.5% FPR (1/8)**—and **0.0% (0/7)** excluding Actos-co-prescribed Sitagliptin—a **6× false-alarm reduction** vs ROR & BCPNN.
- **Historical FDA Catalysts (10 real boxed warnings & recalls, strictly causal pre-action cutoffs):** **90.0% sensitivity (9/10)** with a median early lead time of **+8.0 quarters (2.0 years)** and mean **+11.9 quarters**:
  - **Montelukast (Singulair → Suicidal Ideation):** flagged **+32 quarters (8.0 yrs)** before the 2020 FDA Boxed Warning.
  - **Pioglitazone (Actos → Bladder Cancer):** flagged **+27 quarters (6.75 yrs)** before the 2011 FDA Safety Communication.
  - **Ciprofloxacin (Cipro → Tendon Rupture):** flagged **+16 quarters (4.0 yrs)** before the 2008 FDA Boxed Warning.
  - **Tofacitinib (Xeljanz → Pulmonary Embolism):** honest pre-2019Q3 RCT-first miss—zero post-hoc cherry-picking.

Run any FDA drug or brand name live in one bar at **https://fda.wallstreetdebug.com** and inspect the MIT Python SDK & 0-sorry Lean 4 proofs at **https://github.com/fabien-pierret/fdaradar-safety**.
