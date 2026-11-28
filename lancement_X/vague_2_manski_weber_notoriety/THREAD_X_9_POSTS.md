# Thread 𝕏 — Vague 2 (Samedi 12 juin 2027 · 15h00 NY)

## Post 1/9 (249 chars X / 249 bruts)

When a blockbuster drug hits the news, raw FDA adverse-event counts spike 5x-10x overnight—even if true risk never changed. Naive dashboards panic; skeptics dismiss real dangers as hype. Both fail because they skip Manski-Rosenbaum sensitivity math.

## Post 2/9 (254 chars X / 254 bruts)

In FDARadar (Theorem 1, machine-checked in Lean 4.36.0), we proved sharp Manski-Rosenbaum partial-identification envelopes for BOTH ROR and general 2-parameter (Gamma_1, Gamma_0) PRR under differential under-reporting—with exact attainability in (0,1]^4.

## Post 3/9 (200 chars X / 200 bruts)

Instead of arguing whether a FAERS signal is 'media noise', compute its closed-form Breakdown Point Gamma*: the exact multiplier of differential notoriety required to erase the signal below ROR = 2.0.

## Post 4/9 (252 chars X / 252 bruts)

Cool algebraic discovery we proved in Lean 4 (Unity Breakdown Identity): at threshold tau = 1, the exact PRR breakdown point equals ROR_obs identically for every positive 2x2 table—while for tau > 1, PRR is strictly tighter by exactly a(tau-1)/(tau*b).

## Post 5/9 (206 chars X / 206 bruts)

Real 2026 openFDA stress test on Semaglutide (Ozempic) -> Impaired Gastric Emptying (4,272 FAERS reports): observed ROR = 107.44, Manski lower bound at Gamma = 1.5 is 71.62, breakdown point Gamma* = 53.72x.

## Post 6/9 (224 chars X / 224 bruts)

Translation: even a massive 10x or 20x publicity surge cannot explain away Ozempic's impaired gastric emptying signal. By contrast, clean matched controls like Lipitor or Synthroid collapse below ROR = 1.0 under Gamma = 1.5.

## Post 7/9 (211 chars X / 211 bruts)

What about quarterly acceleration? By Theorem 4 (Lean 4 verified), reaction-share velocity and PRR velocity are exactly invariant under arbitrary two-quarter multiplicative brand publicity surges (k_1, k_2 > 0).

## Post 8/9 (222 chars X / 222 bruts)

On real Atorvastatin FAERS quarters subjected to synthetic 1x to 10x publicity waves: naive raw-count velocity explodes from 1.625 to 16.250. FDARadar's share & PRR velocities stay identically 1.699823 (0.000% distortion).

## Post 9/9 (178 chars X / 212 bruts)

Slide the Gamma notoriety shield yourself on Ozempic, Propecia, Keytruda, or any FDA drug live:
Live Auditor: https://fda.wallstreetdebug.com
Lean 4 Proofs (MIT): https://github.com/fabien-pierret/fdaradar-safety
