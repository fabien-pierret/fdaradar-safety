# Thread 𝕏 — Vague 1 (Samedi 5 juin 2027 · 15h00 NY)

## Post 1/9 (274 chars X / 274 bruts)

Standard FDA safety-signal tools (ROR and BCPNN) cried wolf on 75% of clean control drugs in our real 2004-2026 FAERS audit. We fixed sequential pharmacovigilance with an anytime-valid e-process, proved it in Lean 4 (48 theorems, 0 sorry), and caught warnings 2 years early.

## Post 2/9 (216 chars X / 216 bruts)

Why do classical FAERS screens produce so many false biotech scares? Because PRR, ROR, and BCPNN assume a single static test. Peek every quarter for 20 quarters and false alarms cross 64%—even before media bias hits.

## Post 3/9 (199 chars X / 199 bruts)

Add a modest 1.5x differential reporting shift (Gamma = 1.5) in an 800-run x 40-quarter Monte Carlo benchmark: Naive ROR and BCPNN hit 100.0% false alarms. Naive PRR hits 26.1%. FDARadar holds 0.00%.

## Post 4/9 (247 chars X / 247 bruts)

The math (Theorem 2, machine-checked in Lean 4.36.0): bet quarterly binomial likelihood-ratio mixtures against the odds-scaled composite null p0(Gamma; r0). By Ville's inequality, P(exists t <= T, M_t >= 1/alpha) <= alpha under arbitrary stopping.

## Post 5/9 (194 chars X / 194 bruts)

We tested FDARadar on 8,356 real openFDA FAERS days (2004Q1-2026Q3): 10 historical FDA Boxed Warnings & Recalls with strictly causal cutoffs (zero future leakage) vs 8 matched negative controls.

## Post 6/9 (210 chars X / 210 bruts)

False-positive rate on the 8 real negative controls: Naive ROR 75.0% (6/8), Naive BCPNN 75.0% (6/8), Naive PRR 25.0% (2/8), FDARadar E-Process 12.5% (1/8 — and 0/7 unconfounded). A 6x reduction in false alarms.

## Post 7/9 (208 chars X / 208 bruts)

Early-warning lead time on historical FDA catalysts: 90.0% sensitivity (9/10), +8.0 quarters (2.0 yrs) median lead, +11.9Q mean: Singulair +32Q, Actos +27Q, Cipro +16Q, Chantix +8Q, Invokana +8Q, Pradaxa +4Q.

## Post 8/9 (209 chars X / 209 bruts)

Full transparency: Tofacitinib (Xeljanz) pulmonary embolism was detected first in a randomized clinical trial before FAERS lagged—our causal pre-2019Q3 cutoff honestly scores it as a miss. Zero cherry-picking.

## Post 9/9 (210 chars X / 270 bruts)

Type any FDA drug or brand name into the free 1-bar live auditor or clone the MIT Python SDK & 0-sorry Lean 4 proofs:
Live: https://fda.wallstreetdebug.com
GitHub: https://github.com/fabien-pierret/fdaradar-safety
Paper: https://fabien-pierret.github.io/fdaradar-safety/
