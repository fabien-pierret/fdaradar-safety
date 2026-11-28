# Media Hype Breaks Raw FDA Adverse-Event Counts by 10×—Manski-Rosenbaum Bounds & Exact Invariance Fix It

Whenever a blockbuster drug goes viral in the press or litigation ads—from **GLP-1s (Ozempic)** to **Avandia** and **Zantac**—spontaneous FAERS submissions surge overnight. This is the classic **Weber / notoriety effect**.

Two opposite mistakes then hit biotech markets and safety desks:
1. **Naive count trackers panic** when a brand-wide 5× publicity wave multiplies raw adverse-event counts by 5× even if true clinical risk did not budge.
2. **Skeptics dismiss real signals as "just media noise"** because nobody quantifies *how much* differential notoriety would be required to explain the signal away.

## 1. Exact Manski-Rosenbaum Envelopes & The Unity Breakdown Identity (Theorem 1)
In **FDARadar** (`lean/FDARadarCore.lean`, Theorems 1A–1C), we machine-checked sharp partial-identification bounds on both `ROR` and general 2-parameter `(Γ₁, Γ₀)` `PRR` over observed 2×2 FAERS tables—without assuming background parity—and proved exact attainability over valid reporting probabilities `ρ ∈ (0, 1]⁴`:
- **Breakdown Point Γ*_ROR(τ):** the exact differential notoriety factor required to push the lower bound below threshold τ.
- **Unity Breakdown Identity:** at τ = 1, `Γ*_PRR(1) = ROR_obs` identically for every strictly positive 2×2 table, while for every τ > 1, `PRR` is strictly more conservative than `ROR` by exactly `a(τ − 1) / (τ b)`.

On live 2026 openFDA data:
- **Semaglutide (Ozempic) → Impaired Gastric Emptying** (`4,272` reports): `ROR = 107.44`, Manski lower bound at Γ = 1.5 is **71.62**, breakdown point **Γ* = 53.72×** (you would need >53× differential over-reporting of gastroparesis relative to all other Ozempic reports to push it below 2.0!).
- **Finasteride (Propecia) → Suicidal Ideation** (`1,696` reports): `ROR = 8.35`, breakdown **Γ* = 4.17×**.

## 2. Two-Quarter Double-Scaling Invariance (Theorem 4)
Under an arbitrary brand-wide publicity multiplier `k > 0` scaling a drug's quarterly FAERS reports `(a, b) → (k·a, k·b)`:
- Naive raw-count velocity diverges linearly: on real **Atorvastatin** FAERS data, `k = 1 → 10` blows raw velocity from **1.625 → 16.250**.
- FDARadar's reaction-share velocity and PRR velocity remain **identically 1.699823 (0.000% distortion)** by algebraic cancellation proved in Lean 4 (Theorems 4A–4C).

Inspect any drug's Manski-Rosenbaum sensitivity table live at **https://fda.wallstreetdebug.com**.
