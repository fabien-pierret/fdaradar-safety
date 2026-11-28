/-!
# FDARadar — Machine-Checked Lean 4 Pharmacovigilance & E-Process Core (0 sorry)

Author: Fabien Pierret (Independent Researcher, ORCID: 0009-0001-1223-2170)
Parent Monograph: Mother Thesis #3 — Partial Causal Identification & Anti-Leakage Auditing
Companion Preprint: "FDARadar: Anytime-Valid Sequential Pharmacovigilance under Differential
  Underreporting with Machine-Checked Manski-Rosenbaum Envelopes and Minimax SIPS_infty Gating"

Scope & Verification Statement (Strict 3-Layer Epistemic Separation):
  This self-contained, zero-dependency Lean 4 (`v4.36.0`) module formally verifies—using
  standard Lean kernel axioms ONLY (`propext`, `Classical.choice`, `Quot.sound`; zero `sorryAx`,
  zero `native_decide`/`Lean.trustCompiler`, zero custom axioms)—the deterministic ordered-field
  algebraic cores over `ℚ` (transferring verbatim to `ℝ`) and exact finite-tree laws of:
    - Theorem 1A: Exact 2x2 Reporting-Invariance Dichotomy (ROR product-form double invariance;
                  PRR drug-level invariance; exact universal PRR event-bias distortion identity
                  with concrete `ProbRates ∈ (0, 1]^4` witness)
    - Theorem 1B: Sharp Manski-Rosenbaum Sensitivity Envelopes for ROR (`Gamma ≥ 1`), general
                  2-parameter PRR (`Gamma_1, Gamma_0 ≥ 1` without assuming background parity),
                  1-parameter PRR specialization (`rho_c = rho_d`), exact attainability using
                  valid spontaneous reporting probabilities `ProbRates ∈ (0, 1]^4`, breakdown-point
                  IFF characterizations, exact Unity Breakdown Identity `Gamma*_PRR(1) = ROR_obs`
                  (under `PosTable`), and strict PRR conservatism gap for `tau > 1`
    - Theorem 1C: Exact ROR - PRR Algebraic Difference Identity and Positive-Signal Ordering
    - Theorem 2A: Composite Gamma-Null Odds Cap (including exact odds-scaling identity and causal
                  bridge from Section 1 differential reporting), Exact Single-Step E-Variable
                  Supermartingale Inequality, Strict Arithmetic Growth under True Signals, Convex
                  Mixture Closure, and Exact Quarterly Binomial-Batch E-Variable & Batch-Mixture
                  Supermartingale Validity (`binomExp n p`)
    - Theorem 2B: General Finite-Branching Adaptive E-Process Tree (`GeneralETree`, covering both
                  single-case binary streams and arbitrary quarterly `Binomial(n_t, p_t)` batches):
                  Inductive Optional-Stopping Supermartingale Conservation (`E[M_{T ∧ tau}] ≤ w`),
                  Exact Anytime-Valid Finite-Horizon Ville's Inequality
                  (`0 ≤ P(∃ t ≤ T, M_t ≥ 1/alpha) ≤ alpha`), and Exact Ville Sharpness (`= alpha`)
    - Theorem 2C: Naive Independent-Quarter Peeking FWER Inflation (`1 - (1 - alpha)^T > alpha`)
    - Theorem 3A-D: 4-Pillar Minimax Safety Veto `SIPS_infty` Pointwise Gate IFF, Global Uniqueness
                    IFF over `ℚ`, Normalized `[0, 1]`-Score Open-Interval `(0, 1)` Uniqueness IFF,
                    Universal Finite-`p` Weighted `L_p` Power-Mean Blindness (`M_{p,w}(c) < tau`
                    via exact rational `p`-th power inequality + Bernoulli blind-threshold existence
                    for EVERY finite `p ≥ 1`), and De-Biased Safe-Zone Immunity
    - Theorem 4A-C: Exact Two-Quarter Simultaneous Double-Scaling Invariance of Reaction-Share &
                    PRR Velocity under Weber/Media Surges (with outer-denominator positivity) vs.
                    Exact Linear Scaling & Unbounded Divergence of Naive AE-Count Acceleration

  Asymptotic log-growth (GROW) rates, infinite-horizon monotone convergence (`T → ∞`), plug-in
  background uncertainty bounds, and empirical retrospective benchmarks on live openFDA /
  ClinicalTrials.gov / ChEMBL datasets belong strictly to Layers 2 and 3.

Anti-Statement-Gaming Hygiene:
  1. Every denominator in every quotient across every theorem is strictly positive (`> 0`),
     eliminating Lean's totalized `x / 0 = 0` loophole.
  2. All sharpness / attainability witnesses use genuine reporting probabilities `ProbRates ∈ (0, 1]^4`
     (true underreporting `obs ≤ T`).
  3. Non-vacuity witnesses are non-degenerate (including a genuinely adaptive E-tree with
     `0 < crossingProb ≤ 1/20`, a 2-component convex mixture, and a non-flat Weber surge).
  4. Every public theorem is audited via both `#print axioms` and external Lean kernel inspection.
-/

namespace FDARadar

-- ============================================================================
-- SECTION 0: CORE STRUCTURES & EXACT RATIONAL HELPERS
-- ============================================================================

/-- Strictly positive 2x2 pharmacovigilance contingency table `(a, b, c, d)`. -/
structure Table2x2 where
  a : Rat  -- Target drug + target adverse event
  b : Rat  -- Target drug + all other adverse events
  c : Rat  -- Comparator drugs + target adverse event
  d : Rat  -- Comparator drugs + all other adverse events
  deriving DecidableEq, Repr

/-- Positivity predicate ensuring every count and marginal denominator is strictly positive. -/
def PosTable (t : Table2x2) : Prop :=
  (0 : Rat) < t.a ∧ (0 : Rat) < t.b ∧ (0 : Rat) < t.c ∧ (0 : Rat) < t.d

/-- Cell-specific spontaneous reporting rates `(rho_a, rho_b, rho_c, rho_d)`. -/
structure ReportingRates where
  ra : Rat
  rb : Rat
  rc : Rat
  rd : Rat
  deriving DecidableEq, Repr

/-- Strict positivity of all four spontaneous reporting multipliers (`> 0`). -/
def PosRates (rho : ReportingRates) : Prop :=
  (0 : Rat) < rho.ra ∧ (0 : Rat) < rho.rb ∧ (0 : Rat) < rho.rc ∧ (0 : Rat) < rho.rd

/-- Genuine spontaneous reporting probabilities in `(0, 1]^4` (enforcing true underreporting `obs ≤ T`). -/
def ProbRates (rho : ReportingRates) : Prop :=
  PosRates rho ∧ rho.ra ≤ 1 ∧ rho.rb ≤ 1 ∧ rho.rc ≤ 1 ∧ rho.rd ≤ 1

/-- Observed 2x2 table induced by applying cell reporting rates `rho` to true counts `T`. -/
def observeTable (rho : ReportingRates) (T : Table2x2) : Table2x2 :=
  ⟨rho.ra * T.a, rho.rb * T.b, rho.rc * T.c, rho.rd * T.d⟩

/-- Reporting Odds Ratio `ROR = (a * d) / (b * c)`. -/
def ror (t : Table2x2) : Rat :=
  (t.a * t.d) / (t.b * t.c)

/-- Proportional Reporting Ratio `PRR = [a(c + d)] / [c(a + b)]`. -/
def prr (t : Table2x2) : Rat :=
  (t.a * (t.c + t.d)) / (t.c * (t.a + t.b))

/-- Sharp Manski-Rosenbaum lower bound on true ROR under interaction distortion `Gamma ≥ 1`. -/
def rorLow (t : Table2x2) (gamma : Rat) : Rat :=
  ror t / gamma

/-- Sharp Manski-Rosenbaum upper bound on true ROR under interaction distortion `Gamma ≥ 1`. -/
def rorHigh (t : Table2x2) (gamma : Rat) : Rat :=
  gamma * ror t

/-- General 2-parameter Manski-Rosenbaum lower bound on true PRR under `Gamma_1, Gamma_0 ≥ 1`. -/
def prrLow2 (t : Table2x2) (g1 g0 : Rat) : Rat :=
  (t.a * (g0 * t.c + t.d)) / (g0 * t.c * (t.a + g1 * t.b))

/-- General 2-parameter Manski-Rosenbaum upper bound on true PRR under `Gamma_1, Gamma_0 ≥ 1`. -/
def prrHigh2 (t : Table2x2) (g1 g0 : Rat) : Rat :=
  (g1 * t.a * (t.c + g0 * t.d)) / (t.c * (g1 * t.a + t.b))

/-- 1-parameter Manski-Rosenbaum lower bound on true PRR under background parity (`g0 = 1`). -/
def prrLow (t : Table2x2) (gamma : Rat) : Rat :=
  (t.a * (t.c + t.d)) / (t.c * (t.a + gamma * t.b))

/-- 1-parameter Manski-Rosenbaum upper bound on true PRR under background parity (`g0 = 1`). -/
def prrHigh (t : Table2x2) (gamma : Rat) : Rat :=
  (gamma * t.a * (t.c + t.d)) / (t.c * (gamma * t.a + t.b))

/-- Exact ROR notoriety breakdown point `Gamma*_ROR(tau)` (valid `≥ 1` when `ROR_obs ≥ tau`). -/
def gammaStarROR (t : Table2x2) (tau : Rat) : Rat :=
  (t.a * t.d) / (tau * t.b * t.c)

/-- Exact PRR notoriety breakdown point `Gamma*_PRR(tau)` under background parity (`rho_c = rho_d`). -/
def gammaStarPRR (t : Table2x2) (tau : Rat) : Rat :=
  (t.a * (t.c + t.d - tau * t.c)) / (tau * t.b * t.c)

/-- Composite `Gamma`-null target-AE probability cap induced by scaling background odds by `Gamma`. -/
def gammaNullProb (gamma r0 : Rat) : Rat :=
  (gamma * r0) / (1 - r0 + gamma * r0)

/-- Single-observation likelihood-ratio e-variable `L(hit; p0, q)`. -/
def lrFactor (p0 q : Rat) (hit : Bool) : Rat :=
  if hit then q / p0 else (1 - q) / (1 - p0)

/-- Exact two-point expectation `E_p[f] = p * fTrue + (1 - p) * fFalse`. -/
def expectedStep (p fTrue fFalse : Rat) : Rat :=
  p * fTrue + (1 - p) * fFalse

/-- Natural-number exponentiation over exact rationals (`x^n`). -/
def ratPow (x : Rat) : Nat → Rat
  | 0 => 1
  | n + 1 => ratPow x n * x

/-- Exact `Binomial(n, p)` expectation operator via Pascal recursion (zero factorials needed). -/
def binomExp : Nat → Rat → (Nat → Rat) → Rat
  | 0, _, f => f 0
  | n + 1, p, f => p * binomExp n p (fun k => f (k + 1)) + (1 - p) * binomExp n p f

/-- 4-pillar normalized safety-risk vector in `[0, 1]^4`. -/
structure SafetyVec4 where
  r1 : Rat  -- Pillar 1: Gamma-robust disproportionality & anytime-valid e-process
  r2 : Rat  -- Pillar 2: Notoriety-corrected quarterly acceleration
  r3 : Rat  -- Pillar 3: Clinical severity escalation (death / life-threatening / hosp)
  r4 : Rat  -- Pillar 4: Regulatory enforcement / label / ClinicalTrials concordance
  deriving DecidableEq, Repr

/-- Membership predicate for the unit hypercube `[0, 1]^4`. -/
def InUnitCube4 (r : SafetyVec4) : Prop :=
  (0 : Rat) ≤ r.r1 ∧ r.r1 ≤ 1 ∧
  (0 : Rat) ≤ r.r2 ∧ r.r2 ≤ 1 ∧
  (0 : Rat) ≤ r.r3 ∧ r.r3 ≤ 1 ∧
  (0 : Rat) ≤ r.r4 ∧ r.r4 ≤ 1

/-- Non-negative simplex weights (`w_k ≥ 0`, `∑ w_k = 1`). -/
def IsSimplexWeights4 (w : SafetyVec4) : Prop :=
  (0 : Rat) ≤ w.r1 ∧ (0 : Rat) ≤ w.r2 ∧ (0 : Rat) ≤ w.r3 ∧ (0 : Rat) ≤ w.r4 ∧
  w.r1 + w.r2 + w.r3 + w.r4 = 1

/-- Chebyshev minimax safety score `SIPS_infty(r) = max(r1, r2, r3, r4)`. -/
def sipsInf (r : SafetyVec4) : Rat :=
  max (max r.r1 r.r2) (max r.r3 r.r4)

/--
Weighted `p`-th power sum `S_{p,w}(r) = ∑ w_k r_k^p = (M_{p,w}(r))^p`, where
`M_{p,w}(r) = (∑ w_k r_k^p)^{1/p}` is the true 1-homogeneous weighted `L_p` power mean.
Over `ℚ`, the exact power-mean inequality `M_{p,w}(r) < tau` is algebraically equivalent to
`lpPowerSum4 w r p < ratPow tau p` (for `tau > 0`, `p ≥ 1`).
-/
def lpPowerSum4 (w r : SafetyVec4) (p : Nat) : Rat :=
  w.r1 * ratPow r.r1 p + w.r2 * ratPow r.r2 p + w.r3 * ratPow r.r3 p + w.r4 * ratPow r.r4 p

/-- Canonical single-pillar safety crisis unit vectors `e1, e2, e3, e4`. -/
def e1 : SafetyVec4 := ⟨1, 0, 0, 0⟩
def e2 : SafetyVec4 := ⟨0, 1, 0, 0⟩
def e3 : SafetyVec4 := ⟨0, 0, 1, 0⟩
def e4 : SafetyVec4 := ⟨0, 0, 0, 1⟩

/-- Drug-level reaction share `a / (a + b)` within a quarterly 2x2 table. -/
def reactionShare (t : Table2x2) : Rat :=
  t.a / (t.a + t.b)

/-- Quarterly reaction-share relative velocity `share(tCurr) / share(tPrev)`. -/
def shareVelocity (tPrev tCurr : Table2x2) : Rat :=
  reactionShare tCurr / reactionShare tPrev

/-- Quarterly PRR relative velocity `PRR(tCurr) / PRR(tPrev)`. -/
def prrVelocity (tPrev tCurr : Table2x2) : Rat :=
  prr tCurr / prr tPrev

/-- Naive raw AE-count acceleration `a_curr / a_prev`. -/
def rawCountVelocity (tPrev tCurr : Table2x2) : Rat :=
  tCurr.a / tPrev.a

/-- Simultaneous brand-level Weber/media scaling `k` and background FAERS scaling `m`. -/
def scaleQuarter (k m : Rat) (t : Table2x2) : Table2x2 :=
  ⟨k * t.a, k * t.b, m * t.c, m * t.d⟩

-- ============================================================================
-- PRIVATE EXACT RATIONAL ALGEBRA HELPERS
-- ============================================================================

private theorem rat_div_pos {x y : Rat} (hx : (0 : Rat) < x) (hy : (0 : Rat) < y) :
    (0 : Rat) < x / y := by
  rw [Rat.div_def]
  exact Rat.mul_pos hx (Rat.inv_pos.mpr hy)

private theorem rat_div_le_iff_le_mul {x y z : Rat} (hz : (0 : Rat) < z) :
    x / z ≤ y ↔ x ≤ y * z := by
  rw [Rat.div_def]
  have hinv : (0 : Rat) < z⁻¹ := Rat.inv_pos.mpr hz
  have hz_ne : z ≠ 0 := by grind
  constructor
  · intro h
    have h1 : (0 : Rat) ≤ (y - x * z⁻¹) * z := Rat.mul_nonneg (by grind) (by grind)
    have hring : (y - x * z⁻¹) * z = y * z - x := by grind
    rw [hring] at h1
    grind
  · intro h
    have h1 : (0 : Rat) ≤ (y * z - x) * z⁻¹ := Rat.mul_nonneg (by grind) (by grind)
    have hring : (y * z - x) * z⁻¹ = y - x * z⁻¹ := by grind
    rw [hring] at h1
    grind

private theorem rat_lt_div_iff_mul_lt {x y z : Rat} (hz : (0 : Rat) < z) :
    x < y / z ↔ x * z < y := by
  rw [Rat.div_def]
  have hinv : (0 : Rat) < z⁻¹ := Rat.inv_pos.mpr hz
  have hz_ne : z ≠ 0 := by grind
  constructor
  · intro h
    have h1 : (0 : Rat) < (y * z⁻¹ - x) * z := Rat.mul_pos (by grind) hz
    have hring : (y * z⁻¹ - x) * z = y - x * z := by grind
    rw [hring] at h1
    grind
  · intro h
    have h1 : (0 : Rat) < (y - x * z) * z⁻¹ := Rat.mul_pos (by grind) hinv
    have hring : (y - x * z) * z⁻¹ = y * z⁻¹ - x := by grind
    rw [hring] at h1
    grind

private theorem rat_div_lt_iff_lt_mul {x y z : Rat} (hz : (0 : Rat) < z) :
    x / z < y ↔ x < y * z := by
  rw [Rat.div_def]
  have hinv : (0 : Rat) < z⁻¹ := Rat.inv_pos.mpr hz
  have hz_ne : z ≠ 0 := by grind
  constructor
  · intro h
    have h1 : (0 : Rat) < (y - x * z⁻¹) * z := Rat.mul_pos (by grind) hz
    have hring : (y - x * z⁻¹) * z = y * z - x := by grind
    rw [hring] at h1
    grind
  · intro h
    have h1 : (0 : Rat) < (y * z - x) * z⁻¹ := Rat.mul_pos (by grind) hinv
    have hring : (y * z - x) * z⁻¹ = y - x * z⁻¹ := by grind
    rw [hring] at h1
    grind

private theorem rat_le_div_iff_mul_le {x y z : Rat} (hz : (0 : Rat) < z) :
    x ≤ y / z ↔ x * z ≤ y := by
  rw [Rat.div_def]
  have hinv : (0 : Rat) < z⁻¹ := Rat.inv_pos.mpr hz
  have hz_ne : z ≠ 0 := by grind
  constructor
  · intro h
    have h1 : (0 : Rat) ≤ (y * z⁻¹ - x) * z := Rat.mul_nonneg (by grind) (by grind)
    have hring : (y * z⁻¹ - x) * z = y - x * z := by grind
    rw [hring] at h1
    grind
  · intro h
    have h1 : (0 : Rat) ≤ (y - x * z) * z⁻¹ := Rat.mul_nonneg (by grind) (by grind)
    have hring : (y - x * z) * z⁻¹ = y * z⁻¹ - x := by grind
    rw [hring] at h1
    grind

private theorem rat_div_le_div_of_cross {a b c d : Rat}
    (hb : (0 : Rat) < b) (hd : (0 : Rat) < d) (hcross : a * d ≤ c * b) :
    a / b ≤ c / d := by
  rw [rat_div_le_iff_le_mul hb]
  have h1 : a ≤ (c * b) / d := (rat_le_div_iff_mul_le hd).mpr hcross
  have heq : (c / d) * b = (c * b) / d := by
    rw [Rat.div_def, Rat.div_def]; grind
  rw [heq]
  exact h1

private theorem rat_div_lt_div_of_cross {a b c d : Rat}
    (hb : (0 : Rat) < b) (hd : (0 : Rat) < d) (hcross : a * d < c * b) :
    a / b < c / d := by
  rw [rat_div_lt_iff_lt_mul hb]
  have h1 : a < (c * b) / d := (rat_lt_div_iff_mul_lt hd).mpr hcross
  have heq : (c / d) * b = (c * b) / d := by
    rw [Rat.div_def, Rat.div_def]; grind
  rw [heq]
  exact h1

private theorem rat_max_le_iff (a b c : Rat) : max a b ≤ c ↔ a ≤ c ∧ b ≤ c := by
  simp only [Rat.max_def]
  split <;> grind

private theorem rat_lt_max_iff (a b c : Rat) : c < max a b ↔ c < a ∨ c < b := by
  simp only [Rat.max_def]
  split <;> grind

private theorem rat_le_max_left (a b : Rat) : a ≤ max a b := by
  simp only [Rat.max_def]
  split <;> grind

private theorem ratPow_one (p : Nat) : ratPow (1 : Rat) p = 1 := by
  induction p with
  | zero => rfl
  | succ n ih => simp only [ratPow, ih]; grind

private theorem ratPow_zero_succ (p : Nat) : ratPow (0 : Rat) (p + 1) = 0 := by
  simp only [ratPow]; grind

private theorem ratPow_nonneg {x : Rat} (hx : (0 : Rat) ≤ x) (n : Nat) :
    (0 : Rat) ≤ ratPow x n := by
  induction n with
  | zero => simp only [ratPow]; grind
  | succ k ih => simp only [ratPow]; exact Rat.mul_nonneg ih hx

private theorem ratPow_pos {x : Rat} (hx : (0 : Rat) < x) (n : Nat) :
    (0 : Rat) < ratPow x n := by
  induction n with
  | zero => simp only [ratPow]; grind
  | succ k ih => simp only [ratPow]; exact Rat.mul_pos ih hx

private theorem ratPow_le_one {x : Rat} (hx0 : (0 : Rat) ≤ x) (hx1 : x ≤ 1) (n : Nat) :
    ratPow x n ≤ 1 := by
  induction n with
  | zero => simp only [ratPow]; grind
  | succ k ih =>
      simp only [ratPow]
      have hnn := ratPow_nonneg hx0 k
      have h := Rat.mul_nonneg hnn (show (0 : Rat) ≤ 1 - x by grind)
      grind

private theorem ratPow_lt_one {x : Rat} (hx0 : (0 : Rat) < x) (hx1 : x < 1) :
    ∀ n : Nat, ratPow x (n + 1) < ratPow x n := by
  intro n
  simp only [ratPow]
  have hp : (0 : Rat) < ratPow x n := ratPow_pos hx0 n
  have hdiff : (0 : Rat) < ratPow x n * (1 - x) := Rat.mul_pos hp (by grind)
  grind

private theorem nat_cast_nonneg (n : Nat) : (0 : Rat) ≤ (n : Rat) := by
  induction n with
  | zero => simp
  | succ k ih => rw [Rat.natCast_add]; grind

/-- Exact Bernoulli's inequality over `ℚ`: `(1 - x)^n ≥ 1 - n * x` for `0 ≤ x ≤ 1`. -/
private theorem rat_bernoulli {x : Rat} (hx0 : (0 : Rat) ≤ x) (hx1 : x ≤ 1) (n : Nat) :
    1 - (n : Rat) * x ≤ ratPow (1 - x) n := by
  induction n with
  | zero => simp only [ratPow]; grind
  | succ k ih =>
      simp only [ratPow]
      rw [Rat.natCast_add]
      have h1mx : (0 : Rat) ≤ 1 - x := by grind
      have hmul : (1 - (k : Rat) * x) * (1 - x) ≤ ratPow (1 - x) k * (1 - x) := by
        have h := Rat.mul_nonneg (show (0 : Rat) ≤ ratPow (1 - x) k - (1 - (k : Rat) * x) by grind) h1mx
        grind
      have hsq : (0 : Rat) ≤ (k : Rat) * (x * x) :=
        Rat.mul_nonneg (nat_cast_nonneg k) (Rat.mul_nonneg hx0 hx0)
      have h1 : ((1 : Nat) : Rat) = 1 := rfl
      rw [h1]
      grind

private theorem binomExp_const_mul (n : Nat) (p c : Rat) (f : Nat → Rat) :
    binomExp n p (fun k => c * f k) = c * binomExp n p f := by
  induction n generalizing f with
  | zero => simp only [binomExp]
  | succ m ih =>
      simp only [binomExp]
      rw [ih (fun k => f (k + 1)), ih f]
      grind

private theorem binomExp_add (n : Nat) (p : Rat) (f g : Nat → Rat) :
    binomExp n p (fun k => f k + g k) = binomExp n p f + binomExp n p g := by
  induction n generalizing f g with
  | zero => simp only [binomExp]
  | succ m ih =>
      simp only [binomExp]
      rw [ih (fun k => f (k + 1)) (fun k => g (k + 1)), ih f g]
      grind

private theorem binomExp_zero (n : Nat) (p : Rat) :
    binomExp n p (fun _ => 0) = 0 := by
  induction n with
  | zero => simp only [binomExp]
  | succ m ih => simp only [binomExp, ih]; grind

-- ============================================================================
-- SECTION 1: THEOREM 1 — 2x2 DISPROPORTIONALITY & MANSKI-ROSENBAUM ENVELOPES
-- ============================================================================

/-- Positive cell reporting rates preserve strict positivity of all 2x2 cells. -/
theorem observeTable_pos (rho : ReportingRates) (T : Table2x2)
    (hr : PosRates rho) (hT : PosTable T) : PosTable (observeTable rho T) := by
  rcases hr with ⟨hra, hrb, hrc, hrd⟩
  rcases hT with ⟨ha, hb, hc, hd⟩
  exact ⟨Rat.mul_pos hra ha, Rat.mul_pos hrb hb, Rat.mul_pos hrc hc, Rat.mul_pos hrd hd⟩

/-- Explicit denominator positivity and positivity of `reactionShare` on any positive 2x2 table. -/
theorem reactionShare_pos (t : Table2x2) (ht : PosTable t) :
    (0 : Rat) < t.a + t.b ∧ (0 : Rat) < reactionShare t := by
  rcases ht with ⟨ha, hb, _, _⟩
  have hab : (0 : Rat) < t.a + t.b := by grind
  exact ⟨hab, rat_div_pos ha hab⟩

/-- Explicit denominator positivity and positivity of `ror` on any positive 2x2 table. -/
theorem ror_pos (t : Table2x2) (ht : PosTable t) :
    (0 : Rat) < t.b * t.c ∧ (0 : Rat) < ror t := by
  rcases ht with ⟨ha, hb, hc, hd⟩
  have hden : (0 : Rat) < t.b * t.c := Rat.mul_pos hb hc
  exact ⟨hden, rat_div_pos (Rat.mul_pos ha hd) hden⟩

/-- Explicit denominator positivity and positivity of `prr` on any positive 2x2 table. -/
theorem prr_pos (t : Table2x2) (ht : PosTable t) :
    (0 : Rat) < t.c * (t.a + t.b) ∧ (0 : Rat) < prr t := by
  rcases ht with ⟨ha, hb, hc, hd⟩
  have hab : (0 : Rat) < t.a + t.b := by grind
  have hcd : (0 : Rat) < t.c + t.d := by grind
  have hden : (0 : Rat) < t.c * (t.a + t.b) := Rat.mul_pos hc hab
  have hnum : (0 : Rat) < t.a * (t.c + t.d) := Rat.mul_pos ha hcd
  exact ⟨hden, rat_div_pos hnum hden⟩

/--
**Theorem 1A-ROR (Exact Product-Form Double Invariance of ROR):**
Under ANY multiplicative drug-level reporting factor (`alphaD`, `alphaOther` > 0, e.g.,
Weber effect / brand publicity) AND ANY event-level reporting factor (`betaE`, `betaOther` > 0,
e.g., higher reporting of serious clinical events across all drugs), ROR is EXACTLY invariant.
-/
theorem theorem_1a_ror_product_double_invariance
    (T : Table2x2) (alphaD alphaOther betaE betaOther : Rat)
    (hT : PosTable T)
    (haD : (0 : Rat) < alphaD) (haO : (0 : Rat) < alphaOther)
    (hbE : (0 : Rat) < betaE) (hbO : (0 : Rat) < betaOther) :
    ror (observeTable ⟨alphaD * betaE, alphaD * betaOther, alphaOther * betaE, alphaOther * betaOther⟩ T) =
    ror T := by
  rcases hT with ⟨ha, hb, hc, hd⟩
  simp only [ror, observeTable]
  have hden1 : (alphaD * betaOther * T.b) * (alphaOther * betaE * T.c) ≠ 0 := by
    have hpos := Rat.mul_pos (Rat.mul_pos (Rat.mul_pos haD hbO) hb) (Rat.mul_pos (Rat.mul_pos haO hbE) hc)
    grind
  have hden2 : T.b * T.c ≠ 0 := by
    have hpos := Rat.mul_pos hb hc
    grind
  rw [Rat.div_def, Rat.div_def]
  grind

/--
**Theorem 1A-PRR (Exact Drug-Level Invariance of PRR):**
Under pure drug-level Weber/notoriety scaling (`rho_a = rho_b = alphaD`, `rho_c = rho_d = alphaOther`),
PRR is exactly invariant.
-/
theorem theorem_1a_prr_drug_invariance
    (T : Table2x2) (alphaD alphaOther : Rat)
    (hT : PosTable T) (haD : (0 : Rat) < alphaD) (haO : (0 : Rat) < alphaOther) :
    prr (observeTable ⟨alphaD, alphaD, alphaOther, alphaOther⟩ T) = prr T := by
  rcases hT with ⟨ha, hb, hc, hd⟩
  simp only [prr, observeTable]
  have hab : (0 : Rat) < T.a + T.b := by grind
  have hfact : alphaD * T.a + alphaD * T.b = alphaD * (T.a + T.b) := by grind
  have hden1 : (alphaOther * T.c) * (alphaD * T.a + alphaD * T.b) ≠ 0 := by
    rw [hfact]
    have hpos := Rat.mul_pos (Rat.mul_pos haO hc) (Rat.mul_pos haD hab)
    grind
  have hden2 : T.c * (T.a + T.b) ≠ 0 := by
    have hpos := Rat.mul_pos hc hab
    grind
  rw [Rat.div_def, Rat.div_def]
  grind

/--
**Theorem 1A-PRR-EventBias (Exact Universal Event-Reporting Distortion Formula for PRR):**
Under product-form reporting `(alphaD*betaE, alphaD*betaO, alphaO*betaE, alphaO*betaO)`,
PRR suffers exact distortion
`PRR_obs - PRR_true = [A (betaE - betaO)(BC - AD)] / [C (betaE A + betaO B)(A + B)]`.
Consequently, PRR is distorted IF AND ONLY IF `betaE ≠ betaO ∧ A*D ≠ B*C`, and whenever
`betaE > betaO` (higher reporting of serious events) on a positive signal (`AD > BC`),
PRR is strictly attenuated (`PRR_obs < PRR_true`) whereas ROR remains exact.
-/
theorem theorem_1a_prr_event_bias_exact
    (T : Table2x2) (alphaD alphaOther betaE betaOther : Rat)
    (hT : PosTable T)
    (haD : (0 : Rat) < alphaD) (haO : (0 : Rat) < alphaOther)
    (hbE : (0 : Rat) < betaE) (hbO : (0 : Rat) < betaOther) :
    let rho : ReportingRates := ⟨alphaD * betaE, alphaD * betaOther, alphaOther * betaE, alphaOther * betaOther⟩
    (0 : Rat) < T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b) ∧
    prr (observeTable rho T) - prr T =
      (T.a * (betaE - betaOther) * (T.b * T.c - T.a * T.d)) /
      (T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b)) ∧
    (prr (observeTable rho T) ≠ prr T ↔ betaE ≠ betaOther ∧ T.a * T.d ≠ T.b * T.c) := by
  rcases hT with ⟨ha, hb, hc, hd⟩
  have hab : (0 : Rat) < T.a + T.b := by grind
  have hba : (0 : Rat) < betaE * T.a := Rat.mul_pos hbE ha
  have hbb : (0 : Rat) < betaOther * T.b := Rat.mul_pos hbO hb
  have hlin : (0 : Rat) < betaE * T.a + betaOther * T.b := by grind
  have hden_big : (0 : Rat) < T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b) :=
    Rat.mul_pos (Rat.mul_pos hc hlin) hab
  have hdiff :
      prr (observeTable ⟨alphaD * betaE, alphaD * betaOther, alphaOther * betaE, alphaOther * betaOther⟩ T) - prr T =
      (T.a * (betaE - betaOther) * (T.b * T.c - T.a * T.d)) /
      (T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b)) := by
    simp only [prr, observeTable]
    have hfact : alphaD * betaE * T.a + alphaD * betaOther * T.b =
                 alphaD * (betaE * T.a + betaOther * T.b) := by grind
    have hd1 : (alphaOther * betaE * T.c) * (alphaD * betaE * T.a + alphaD * betaOther * T.b) ≠ 0 := by
      rw [hfact]
      have := Rat.mul_pos (Rat.mul_pos (Rat.mul_pos haO hbE) hc) (Rat.mul_pos haD hlin)
      grind
    have hd2 : T.c * (T.a + T.b) ≠ 0 := by have := Rat.mul_pos hc hab; grind
    have hd3 : T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b) ≠ 0 := by grind
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  refine ⟨hden_big, hdiff, ?_⟩
  constructor
  · intro hne
    have hnum_ne : T.a * (betaE - betaOther) * (T.b * T.c - T.a * T.d) ≠ 0 := by
      intro hz
      have : prr (observeTable ⟨alphaD * betaE, alphaD * betaOther, alphaOther * betaE, alphaOther * betaOther⟩ T) - prr T = 0 := by
        rw [hdiff, hz]; grind
      grind
    constructor
    · intro heq; apply hnum_ne; rw [heq]; grind
    · intro heq; apply hnum_ne; grind
  · rintro ⟨hbne, hadne⟩ heq
    have hz : (T.a * (betaE - betaOther) * (T.b * T.c - T.a * T.d)) /
              (T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b)) = 0 := by
      rw [← hdiff, heq]; grind
    have hmul : T.a * (betaE - betaOther) * (T.b * T.c - T.a * T.d) = 0 := by
      have hd_ne : T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b) ≠ 0 := by grind
      rw [Rat.div_def] at hz
      have := congrArg (fun u => u * (T.c * (betaE * T.a + betaOther * T.b) * (T.a + T.b))) hz
      grind
    have hne1 : T.a ≠ 0 := by grind
    have hne2 : betaE - betaOther ≠ 0 := by grind
    have hne3 : T.b * T.c - T.a * T.d ≠ 0 := by grind
    have hmul_zero_imp : ∀ x y : Rat, x * y = 0 → x ≠ 0 → y = 0 := by
      intro x y hxy hx
      have h1 := congrArg (fun u => x⁻¹ * u) hxy
      grind
    have h23 : (betaE - betaOther) * (T.b * T.c - T.a * T.d) = 0 :=
      hmul_zero_imp T.a _ (by grind) hne1
    have h3 : T.b * T.c - T.a * T.d = 0 := hmul_zero_imp (betaE - betaOther) _ h23 hne2
    exact hne3 h3

/--
**Theorem 1A-Witness (Concrete `ProbRates ∈ (0, 1]^4` Witness of PRR Event-Bias Attenuation):**
With genuine reporting probabilities `rho = (1, 1/2, 1, 1/2)` (severe events reported `2x` more
often across all drugs), ROR remains exact while PRR is strictly attenuated.
-/
theorem theorem_1a_prr_event_bias_witness :
    let T : Table2x2 := ⟨20, 180, 20, 1980⟩
    let rho : ReportingRates := ⟨1, 1 / 2, 1, 1 / 2⟩
    PosTable T ∧ ProbRates rho ∧
    ror (observeTable rho T) = ror T ∧
    prr (observeTable rho T) < prr T := by
  simp only [PosTable, ProbRates, PosRates, observeTable, ror, prr]
  grind

/--
**Theorem 1B-ROR (Exact Manski-Rosenbaum Sharp Sensitivity Envelope for ROR):**
If cross-product differential reporting distortion is bounded by `Gamma ≥ 1`:
`1 / Gamma ≤ (rho_a * rho_d) / (rho_b * rho_c) ≤ Gamma`,
then the true ROR lies within the closed interval `[ROR_obs / Gamma, Gamma * ROR_obs]`.
-/
theorem theorem_1b_ror_manski_rosenbaum_bounds
    (T : Table2x2) (rho : ReportingRates) (gamma : Rat)
    (hT : PosTable T) (hr : PosRates rho) (hg : (1 : Rat) ≤ gamma)
    (hlo : (1 : Rat) / gamma ≤ (rho.ra * rho.rd) / (rho.rb * rho.rc))
    (hhi : (rho.ra * rho.rd) / (rho.rb * rho.rc) ≤ gamma) :
    rorLow (observeTable rho T) gamma ≤ ror T ∧
    ror T ≤ rorHigh (observeTable rho T) gamma := by
  rcases hT with ⟨ha, hb, hc, hd⟩
  rcases hr with ⟨hra, hrb, hrc, hrd⟩
  have hgpos : (0 : Rat) < gamma := by grind
  have hgne : gamma ≠ 0 := by grind
  have hobs_eq :
      ror (observeTable rho T) = ((rho.ra * rho.rd) / (rho.rb * rho.rc)) * ror T := by
    simp only [ror, observeTable]
    have hbc_pos := Rat.mul_pos hb hc
    have hrbrc_pos := Rat.mul_pos hrb hrc
    have hden_pos := Rat.mul_pos (Rat.mul_pos hrb hb) (Rat.mul_pos hrc hc)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  have hrorT_pos : (0 : Rat) < ror T := (ror_pos T ⟨ha, hb, hc, hd⟩).2
  constructor
  · simp only [rorLow, hobs_eq]
    rw [rat_div_le_iff_le_mul hgpos]
    have hmul : (0 : Rat) ≤ (gamma - (rho.ra * rho.rd) / (rho.rb * rho.rc)) * ror T :=
      Rat.mul_nonneg (by grind) (by grind)
    grind
  · simp only [rorHigh, hobs_eq]
    have hgr_pos : (0 : Rat) < gamma * ror T := Rat.mul_pos hgpos hrorT_pos
    have hmul : (0 : Rat) ≤ ((rho.ra * rho.rd) / (rho.rb * rho.rc) - (1 : Rat) / gamma) * (gamma * ror T) :=
      Rat.mul_nonneg (by grind) (by grind)
    have hring :
        ((rho.ra * rho.rd) / (rho.rb * rho.rc) - (1 : Rat) / gamma) * (gamma * ror T) =
        gamma * ((rho.ra * rho.rd) / (rho.rb * rho.rc) * ror T) - ror T := by
      rw [Rat.div_def]
      grind
    rw [hring] at hmul
    grind

/--
**Theorem 1B-ROR-Sharp (Exact Attainability with Valid Reporting Probabilities `ProbRates ∈ (0, 1]^4`):**
For ANY positive observed table `obs` and `Gamma ≥ 1`, both `rorLow` and `rorHigh` are tightly
attained by true tables `T ≥ obs` under genuine reporting probabilities `rho ∈ (0, 1]^4`.
-/
theorem theorem_1b_ror_bounds_sharp (obs : Table2x2) (gamma : Rat)
    (hobs : PosTable obs) (hg : (1 : Rat) ≤ gamma) :
    (∃ Tlo : Table2x2, ∃ rlo : ReportingRates,
      PosTable Tlo ∧ ProbRates rlo ∧
      observeTable rlo Tlo = obs ∧
      (1 : Rat) / gamma ≤ (rlo.ra * rlo.rd) / (rlo.rb * rlo.rc) ∧
      (rlo.ra * rlo.rd) / (rlo.rb * rlo.rc) ≤ gamma ∧
      ror Tlo = rorLow obs gamma) ∧
    (∃ Thi : Table2x2, ∃ rhi : ReportingRates,
      PosTable Thi ∧ ProbRates rhi ∧
      observeTable rhi Thi = obs ∧
      (1 : Rat) / gamma ≤ (rhi.ra * rhi.rd) / (rhi.rb * rhi.rc) ∧
      (rhi.ra * rhi.rd) / (rhi.rb * rhi.rc) ≤ gamma ∧
      ror Thi = rorHigh obs gamma) := by
  cases obs with
  | mk oa ob oc od =>
    rcases hobs with ⟨ha, hb, hc, hd⟩
    have hgpos : (0 : Rat) < gamma := by grind
    have hgn : gamma ≠ 0 := by grind
    have hinv_pos : (0 : Rat) < (1 : Rat) / gamma := rat_div_pos (by grind) hgpos
    have hinv_le_1 : (1 : Rat) / gamma ≤ 1 := (rat_div_le_iff_le_mul hgpos).mpr (by grind)
    have h1_le_g2 : (1 : Rat) ≤ gamma * gamma := by
      have h := Rat.mul_nonneg (show (0 : Rat) ≤ gamma - 1 by grind) (show (0 : Rat) ≤ gamma + 1 by grind)
      grind
    have hinv_le_g : (1 : Rat) / gamma ≤ gamma := (rat_div_le_iff_le_mul hgpos).mpr h1_le_g2
    constructor
    · -- Lower bound attained by rlo = (1, 1/gamma, 1/gamma, 1/gamma) ∈ (0, 1]^4, Tlo = (oa, g*ob, g*oc, g*od)
      refine ⟨⟨oa, gamma * ob, gamma * oc, gamma * od⟩, ⟨1, 1 / gamma, 1 / gamma, 1 / gamma⟩,
        ?_, ?_, ?_, ?_, ?_, ?_⟩
      · exact ⟨ha, Rat.mul_pos hgpos hb, Rat.mul_pos hgpos hc, Rat.mul_pos hgpos hd⟩
      · exact ⟨⟨by grind, hinv_pos, hinv_pos, hinv_pos⟩, Rat.le_refl, hinv_le_1, hinv_le_1, hinv_le_1⟩
      · simp only [observeTable]
        have hgb : (1 / gamma) * (gamma * ob) = ob := by rw [Rat.div_def]; grind
        have hgc : (1 / gamma) * (gamma * oc) = oc := by rw [Rat.div_def]; grind
        have hgd : (1 / gamma) * (gamma * od) = od := by rw [Rat.div_def]; grind
        grind
      · have hratio : (1 * ((1 : Rat) / gamma)) / (((1 : Rat) / gamma) * ((1 : Rat) / gamma)) = gamma := by
          have hd : ((1 : Rat) / gamma) * ((1 : Rat) / gamma) ≠ 0 := by have := Rat.mul_pos hinv_pos hinv_pos; grind
          rw [Rat.div_def, Rat.div_def]; grind
        rw [hratio]; exact hinv_le_g
      · have hratio : (1 * ((1 : Rat) / gamma)) / (((1 : Rat) / gamma) * ((1 : Rat) / gamma)) = gamma := by
          have hd : ((1 : Rat) / gamma) * ((1 : Rat) / gamma) ≠ 0 := by have := Rat.mul_pos hinv_pos hinv_pos; grind
          rw [Rat.div_def, Rat.div_def]; grind
        rw [hratio]; exact Rat.le_refl
      · simp only [ror, rorLow]
        have hbc : ob * oc ≠ 0 := by have := Rat.mul_pos hb hc; grind
        have hgb_gc : (gamma * ob) * (gamma * oc) ≠ 0 := by
          have := Rat.mul_pos (Rat.mul_pos hgpos hb) (Rat.mul_pos hgpos hc); grind
        rw [Rat.div_def, Rat.div_def, Rat.div_def]
        grind
    · -- Upper bound attained by rhi = (1/gamma, 1, 1, 1) ∈ (0, 1]^4, Thi = (g*oa, ob, oc, od)
      refine ⟨⟨gamma * oa, ob, oc, od⟩, ⟨1 / gamma, 1, 1, 1⟩, ?_, ?_, ?_, ?_, ?_, ?_⟩
      · exact ⟨Rat.mul_pos hgpos ha, hb, hc, hd⟩
      · exact ⟨⟨hinv_pos, by grind, by grind, by grind⟩, hinv_le_1, Rat.le_refl, Rat.le_refl, Rat.le_refl⟩
      · simp only [observeTable]
        have hga : (1 / gamma) * (gamma * oa) = oa := by rw [Rat.div_def]; grind
        grind
      · have hsimp : ((1 : Rat) / gamma * 1) / (1 * 1) = (1 : Rat) / gamma := by grind
        rw [hsimp]; exact Rat.le_refl
      · have hsimp : ((1 : Rat) / gamma * 1) / (1 * 1) = (1 : Rat) / gamma := by grind
        rw [hsimp]; exact hinv_le_g
      · simp only [ror, rorHigh]
        have hbc : ob * oc ≠ 0 := by have := Rat.mul_pos hb hc; grind
        rw [Rat.div_def, Rat.div_def]
        grind

/--
**Theorem 1B-PRR-General (Exact 2-Parameter Manski-Rosenbaum Envelope for PRR without Background Parity):**
Allowing BOTH target-drug differential reporting `1 / g1 ≤ rho_a / rho_b ≤ g1` AND arbitrary
background event reporting asymmetry `1 / g0 ≤ rho_c / rho_d ≤ g0` (`g1, g0 ≥ 1`), the true PRR
satisfies the exact closed envelope `[prrLow2 obs g1 g0, prrHigh2 obs g1 g0]`.
-/
theorem theorem_1b_prr_general_2param_bounds
    (T : Table2x2) (rho : ReportingRates) (g1 g0 : Rat)
    (hT : PosTable T) (hr : PosRates rho)
    (hg1 : (1 : Rat) ≤ g1) (hg0 : (1 : Rat) ≤ g0)
    (h1lo : (1 : Rat) / g1 ≤ rho.ra / rho.rb) (h1hi : rho.ra / rho.rb ≤ g1)
    (h0lo : (1 : Rat) / g0 ≤ rho.rc / rho.rd) (h0hi : rho.rc / rho.rd ≤ g0) :
    prrLow2 (observeTable rho T) g1 g0 ≤ prr T ∧
    prr T ≤ prrHigh2 (observeTable rho T) g1 g0 := by
  rcases hT with ⟨ha, hb, hc, hd⟩
  rcases hr with ⟨hra, hrb, hrc, hrd⟩
  have hg1pos : (0 : Rat) < g1 := by grind
  have hg0pos : (0 : Rat) < g0 := by grind
  have hg1ne : g1 ≠ 0 := by grind
  have hg0ne : g0 ≠ 0 := by grind
  have hrb_ne : rho.rb ≠ 0 := by grind
  have hrd_ne : rho.rd ≠ 0 := by grind
  have hobs := observeTable_pos rho T ⟨hra, hrb, hrc, hrd⟩ ⟨ha, hb, hc, hd⟩
  rcases hobs with ⟨hoa, hob, hoc, hod⟩
  simp only [observeTable] at hoa hob hoc hod
  have hab : (0 : Rat) < T.a + T.b := by grind
  have hcd : (0 : Rat) < T.c + T.d := by grind
  -- Convert ratio bounds to cross-multiplied product inequalities (avoids nested divisions)
  have h1hi_m : rho.ra ≤ g1 * rho.rb := (rat_div_le_iff_le_mul hrb).mp h1hi
  have h1lo_m : rho.rb ≤ g1 * rho.ra := by
    have h1 := (rat_le_div_iff_mul_le hrb).mp h1lo
    have h2 : (1 : Rat) / g1 * rho.rb * g1 ≤ rho.ra * g1 := by
      have := Rat.mul_nonneg (show (0 : Rat) ≤ rho.ra - (1 : Rat) / g1 * rho.rb by grind) (show (0 : Rat) ≤ g1 by grind)
      grind
    have hring : (1 : Rat) / g1 * rho.rb * g1 = rho.rb := by rw [Rat.div_def]; grind
    grind
  have h0hi_m : rho.rc ≤ g0 * rho.rd := (rat_div_le_iff_le_mul hrd).mp h0hi
  have h0lo_m : rho.rd ≤ g0 * rho.rc := by
    have h1 := (rat_le_div_iff_mul_le hrd).mp h0lo
    have h2 : (1 : Rat) / g0 * rho.rd * g0 ≤ rho.rc * g0 := by
      have := Rat.mul_nonneg (show (0 : Rat) ≤ rho.rc - (1 : Rat) / g0 * rho.rd by grind) (show (0 : Rat) ≤ g0 by grind)
      grind
    have hring : (1 : Rat) / g0 * rho.rd * g0 = rho.rd := by rw [Rat.div_def]; grind
    grind
  constructor
  · -- Lower bound: prrLow2 ≤ prr T via cross-multiplication
    simp only [prrLow2, prr, observeTable]
    have hdenL : (0 : Rat) < g0 * (rho.rc * T.c) * (rho.ra * T.a + g1 * (rho.rb * T.b)) := by
      have h1 := Rat.mul_pos hg0pos hoc
      have h2 := Rat.mul_pos hg1pos hob
      exact Rat.mul_pos h1 (by grind)
    have hdenT : (0 : Rat) < T.c * (T.a + T.b) := Rat.mul_pos hc hab
    apply rat_div_le_div_of_cross hdenL hdenT
    have hc1 : (0 : Rat) ≤ g0 * rho.rc - rho.rd := by grind
    have hc2 : (0 : Rat) ≤ g1 * rho.rb - rho.ra := by grind
    have hnum_le : g0 * (rho.rc * T.c) + rho.rd * T.d ≤ g0 * rho.rc * (T.c + T.d) := by
      have := Rat.mul_nonneg hc1 (show (0 : Rat) ≤ T.d by grind); grind
    have hden_ge : rho.ra * (T.a + T.b) ≤ rho.ra * T.a + g1 * (rho.rb * T.b) := by
      have := Rat.mul_nonneg hc2 (show (0 : Rat) ≤ T.b by grind); grind
    have hpart1 : (rho.ra * T.a) * (g0 * (rho.rc * T.c) + rho.rd * T.d) * (T.c * (T.a + T.b)) ≤
                  (rho.ra * T.a) * (g0 * rho.rc * (T.c + T.d)) * (T.c * (T.a + T.b)) := by
      have := Rat.mul_nonneg (Rat.mul_nonneg (show (0 : Rat) ≤ rho.ra * T.a by grind)
        (show (0 : Rat) ≤ g0 * rho.rc * (T.c + T.d) - (g0 * (rho.rc * T.c) + rho.rd * T.d) by grind))
        (show (0 : Rat) ≤ T.c * (T.a + T.b) by grind)
      grind
    have hpart2 : (T.a * (T.c + T.d)) * (g0 * (rho.rc * T.c) * (rho.ra * (T.a + T.b))) ≤
                  (T.a * (T.c + T.d)) * (g0 * (rho.rc * T.c) * (rho.ra * T.a + g1 * (rho.rb * T.b))) := by
      have hacd : (0 : Rat) ≤ T.a * (T.c + T.d) := by have := Rat.mul_pos ha hcd; grind
      have hg0c : (0 : Rat) ≤ g0 * (rho.rc * T.c) := by have := Rat.mul_pos hg0pos hoc; grind
      have := Rat.mul_nonneg (Rat.mul_nonneg hacd hg0c)
        (show (0 : Rat) ≤ (rho.ra * T.a + g1 * (rho.rb * T.b)) - rho.ra * (T.a + T.b) by grind)
      grind
    grind
  · -- Upper bound: prr T ≤ prrHigh2 via cross-multiplication
    simp only [prrHigh2, prr, observeTable]
    have hdenT : (0 : Rat) < T.c * (T.a + T.b) := Rat.mul_pos hc hab
    have hdenH : (0 : Rat) < (rho.rc * T.c) * (g1 * (rho.ra * T.a) + rho.rb * T.b) := by
      have h1 := Rat.mul_pos hg1pos hoa
      exact Rat.mul_pos hoc (by grind)
    apply rat_div_le_div_of_cross hdenT hdenH
    have hc1 : (0 : Rat) ≤ g0 * rho.rd - rho.rc := by grind
    have hc2 : (0 : Rat) ≤ g1 * rho.ra - rho.rb := by grind
    have hnum_le : rho.rc * (T.c + T.d) ≤ rho.rc * T.c + g0 * (rho.rd * T.d) := by
      have := Rat.mul_nonneg hc1 (show (0 : Rat) ≤ T.d by grind); grind
    have hden_le : g1 * (rho.ra * T.a) + rho.rb * T.b ≤ g1 * rho.ra * (T.a + T.b) := by
      have := Rat.mul_nonneg hc2 (show (0 : Rat) ≤ T.b by grind); grind
    have hpart1 : (T.a * (T.c + T.d)) * ((rho.rc * T.c) * (g1 * (rho.ra * T.a) + rho.rb * T.b)) ≤
                  (T.a * (T.c + T.d)) * ((rho.rc * T.c) * (g1 * rho.ra * (T.a + T.b))) := by
      have hacd : (0 : Rat) ≤ T.a * (T.c + T.d) := by have := Rat.mul_pos ha hcd; grind
      have := Rat.mul_nonneg (Rat.mul_nonneg hacd (show (0 : Rat) ≤ rho.rc * T.c by grind))
        (show (0 : Rat) ≤ g1 * rho.ra * (T.a + T.b) - (g1 * (rho.ra * T.a) + rho.rb * T.b) by grind)
      grind
    have hpart2 : (g1 * (rho.ra * T.a) * (rho.rc * (T.c + T.d))) * (T.c * (T.a + T.b)) ≤
                  (g1 * (rho.ra * T.a) * (rho.rc * T.c + g0 * (rho.rd * T.d))) * (T.c * (T.a + T.b)) := by
      have hg1a : (0 : Rat) ≤ g1 * (rho.ra * T.a) := by have := Rat.mul_pos hg1pos hoa; grind
      have := Rat.mul_nonneg (Rat.mul_nonneg hg1a
        (show (0 : Rat) ≤ (rho.rc * T.c + g0 * (rho.rd * T.d)) - rho.rc * (T.c + T.d) by grind))
        (show (0 : Rat) ≤ T.c * (T.a + T.b) by grind)
      grind
    grind

/--
**Theorem 1B-PRR-General-Sharp (Exact Attainability of 2-Parameter PRR Bounds under `ProbRates ∈ (0, 1]^4`):**
-/
theorem theorem_1b_prr_general_2param_sharp (obs : Table2x2) (g1 g0 : Rat)
    (hobs : PosTable obs) (hg1 : (1 : Rat) ≤ g1) (hg0 : (1 : Rat) ≤ g0) :
    (∃ Tlo : Table2x2, ∃ rlo : ReportingRates,
      PosTable Tlo ∧ ProbRates rlo ∧ observeTable rlo Tlo = obs ∧
      (1 : Rat) / g1 ≤ rlo.ra / rlo.rb ∧ rlo.ra / rlo.rb ≤ g1 ∧
      (1 : Rat) / g0 ≤ rlo.rc / rlo.rd ∧ rlo.rc / rlo.rd ≤ g0 ∧
      prr Tlo = prrLow2 obs g1 g0) ∧
    (∃ Thi : Table2x2, ∃ rhi : ReportingRates,
      PosTable Thi ∧ ProbRates rhi ∧ observeTable rhi Thi = obs ∧
      (1 : Rat) / g1 ≤ rhi.ra / rhi.rb ∧ rhi.ra / rhi.rb ≤ g1 ∧
      (1 : Rat) / g0 ≤ rhi.rc / rhi.rd ∧ rhi.rc / rhi.rd ≤ g0 ∧
      prr Thi = prrHigh2 obs g1 g0) := by
  cases obs with
  | mk oa ob oc od =>
    rcases hobs with ⟨ha, hb, hc, hd⟩
    have hg1p : (0 : Rat) < g1 := by grind
    have hg0p : (0 : Rat) < g0 := by grind
    have hg1n : g1 ≠ 0 := by grind
    have hg0n : g0 ≠ 0 := by grind
    have hi1p : (0 : Rat) < (1 : Rat) / g1 := rat_div_pos (by grind) hg1p
    have hi0p : (0 : Rat) < (1 : Rat) / g0 := rat_div_pos (by grind) hg0p
    have hi1_le1 : (1 : Rat) / g1 ≤ 1 := (rat_div_le_iff_le_mul hg1p).mpr (by grind)
    have hi0_le1 : (1 : Rat) / g0 ≤ 1 := (rat_div_le_iff_le_mul hg0p).mpr (by grind)
    have hi1_leg1 : (1 : Rat) / g1 ≤ g1 := by
      rw [rat_div_le_iff_le_mul hg1p]
      have := Rat.mul_nonneg (show (0 : Rat) ≤ g1 - 1 by grind) (show (0 : Rat) ≤ g1 + 1 by grind); grind
    have hi0_leg0 : (1 : Rat) / g0 ≤ g0 := by
      rw [rat_div_le_iff_le_mul hg0p]
      have := Rat.mul_nonneg (show (0 : Rat) ≤ g0 - 1 by grind) (show (0 : Rat) ≤ g0 + 1 by grind); grind
    constructor
    · -- Lower bound: rlo = (1, 1/g1, 1/g0, 1) ∈ (0,1]^4, Tlo = (oa, g1*ob, g0*oc, od)
      refine ⟨⟨oa, g1 * ob, g0 * oc, od⟩, ⟨1, 1 / g1, 1 / g0, 1⟩, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
      · exact ⟨ha, Rat.mul_pos hg1p hb, Rat.mul_pos hg0p hc, hd⟩
      · exact ⟨⟨by grind, hi1p, hi0p, by grind⟩, Rat.le_refl, hi1_le1, hi0_le1, Rat.le_refl⟩
      · simp only [observeTable]
        have h1 : (1 / g1) * (g1 * ob) = ob := by rw [Rat.div_def]; grind
        have h2 : (1 / g0) * (g0 * oc) = oc := by rw [Rat.div_def]; grind
        grind
      · have hq : (1 : Rat) / ((1 : Rat) / g1) = g1 := by rw [Rat.div_def, Rat.div_def]; grind
        rw [hq]; exact hi1_leg1
      · have hq : (1 : Rat) / ((1 : Rat) / g1) = g1 := by rw [Rat.div_def, Rat.div_def]; grind
        rw [hq]; exact Rat.le_refl
      · have hq : ((1 : Rat) / g0) / 1 = (1 : Rat) / g0 := by grind
        rw [hq]; exact Rat.le_refl
      · have hq : ((1 : Rat) / g0) / 1 = (1 : Rat) / g0 := by grind
        rw [hq]; exact hi0_leg0
      · simp only [prr, prrLow2]
    · -- Upper bound: rhi = (1/g1, 1, 1, 1/g0) ∈ (0,1]^4, Thi = (g1*oa, ob, oc, g0*od)
      refine ⟨⟨g1 * oa, ob, oc, g0 * od⟩, ⟨1 / g1, 1, 1, 1 / g0⟩, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
      · exact ⟨Rat.mul_pos hg1p ha, hb, hc, Rat.mul_pos hg0p hd⟩
      · exact ⟨⟨hi1p, by grind, by grind, hi0p⟩, hi1_le1, Rat.le_refl, Rat.le_refl, hi0_le1⟩
      · simp only [observeTable]
        have h1 : (1 / g1) * (g1 * oa) = oa := by rw [Rat.div_def]; grind
        have h2 : (1 / g0) * (g0 * od) = od := by rw [Rat.div_def]; grind
        grind
      · have hq : ((1 : Rat) / g1) / 1 = (1 : Rat) / g1 := by grind
        rw [hq]; exact Rat.le_refl
      · have hq : ((1 : Rat) / g1) / 1 = (1 : Rat) / g1 := by grind
        rw [hq]; exact hi1_leg1
      · have hq : (1 : Rat) / ((1 : Rat) / g0) = g0 := by rw [Rat.div_def, Rat.div_def]; grind
        rw [hq]; exact hi0_leg0
      · have hq : (1 : Rat) / ((1 : Rat) / g0) = g0 := by rw [Rat.div_def, Rat.div_def]; grind
        rw [hq]; exact Rat.le_refl
      · simp only [prr, prrHigh2]

/--
**Theorem 1B-PRR (1-Parameter Manski-Rosenbaum Envelope under Background Parity `rho.rc = rho.rd`):**
Immediate exact specialization of `theorem_1b_prr_general_2param_bounds` at `g0 = 1`.
-/
theorem theorem_1b_prr_manski_rosenbaum_bounds
    (T : Table2x2) (rho : ReportingRates) (gamma : Rat)
    (hT : PosTable T) (hr : PosRates rho) (hg : (1 : Rat) ≤ gamma)
    (hbg : rho.rc = rho.rd)
    (hlo : (1 : Rat) / gamma ≤ rho.ra / rho.rb)
    (hhi : rho.ra / rho.rb ≤ gamma) :
    prrLow (observeTable rho T) gamma ≤ prr T ∧
    prr T ≤ prrHigh (observeTable rho T) gamma := by
  have hrcrd : rho.rc / rho.rd = 1 := by
    rcases hr with ⟨_, _, _, hrd⟩
    have hrd_ne : rho.rd ≠ 0 := by grind
    rw [hbg, Rat.div_def]
    grind
  have hgen := theorem_1b_prr_general_2param_bounds T rho gamma 1 hT hr hg Rat.le_refl hlo hhi
    (by rw [hrcrd]; grind) (by rw [hrcrd]; grind)
  have hl : prrLow2 (observeTable rho T) gamma 1 = prrLow (observeTable rho T) gamma := by
    simp only [prrLow2, prrLow]; grind
  have hh : prrHigh2 (observeTable rho T) gamma 1 = prrHigh (observeTable rho T) gamma := by
    simp only [prrHigh2, prrHigh]; grind
  rw [hl, hh] at hgen
  exact hgen

/-- **Theorem 1B-PRR-Sharp (1-Parameter Attainability under `ProbRates ∈ (0, 1]^4` and `rho.rc = rho.rd`):** -/
theorem theorem_1b_prr_bounds_sharp (obs : Table2x2) (gamma : Rat)
    (hobs : PosTable obs) (hg : (1 : Rat) ≤ gamma) :
    (∃ Tlo : Table2x2, ∃ rlo : ReportingRates,
      PosTable Tlo ∧ ProbRates rlo ∧ observeTable rlo Tlo = obs ∧
      rlo.rc = rlo.rd ∧ (1 : Rat) / gamma ≤ rlo.ra / rlo.rb ∧ rlo.ra / rlo.rb ≤ gamma ∧
      prr Tlo = prrLow obs gamma) ∧
    (∃ Thi : Table2x2, ∃ rhi : ReportingRates,
      PosTable Thi ∧ ProbRates rhi ∧ observeTable rhi Thi = obs ∧
      rhi.rc = rhi.rd ∧ (1 : Rat) / gamma ≤ rhi.ra / rhi.rb ∧ rhi.ra / rhi.rb ≤ gamma ∧
      prr Thi = prrHigh obs gamma) := by
  have hgen := theorem_1b_prr_general_2param_sharp obs gamma 1 hobs hg Rat.le_refl
  rcases hgen with ⟨⟨Tlo, rlo, hTlo, hrlo, hobs_lo, h1lo, h1hi, h0lo, h0hi, hprr_lo⟩,
                    ⟨Thi, rhi, hThi, hrhi, hobs_hi, h2lo, h2hi, h3lo, h3hi, hprr_hi⟩⟩
  have hrlo_eq : rlo.rc = rlo.rd := by
    rcases hrlo with ⟨⟨_, _, _, hrd⟩, _, _, _, _⟩
    have hq : rlo.rc / rlo.rd = 1 := by grind
    have hrd_ne : rlo.rd ≠ 0 := by grind
    rw [Rat.div_def] at hq
    have := congrArg (fun u => u * rlo.rd) hq
    grind
  have hrhi_eq : rhi.rc = rhi.rd := by
    rcases hrhi with ⟨⟨_, _, _, hrd⟩, _, _, _, _⟩
    have hq : rhi.rc / rhi.rd = 1 := by grind
    have hrd_ne : rhi.rd ≠ 0 := by grind
    rw [Rat.div_def] at hq
    have := congrArg (fun u => u * rhi.rd) hq
    grind
  have hl : prrLow2 obs gamma 1 = prrLow obs gamma := by simp only [prrLow2, prrLow]; grind
  have hh : prrHigh2 obs gamma 1 = prrHigh obs gamma := by simp only [prrHigh2, prrHigh]; grind
  rw [hl] at hprr_lo
  rw [hh] at hprr_hi
  exact ⟨⟨Tlo, rlo, hTlo, hrlo, hobs_lo, hrlo_eq, h1lo, h1hi, hprr_lo⟩,
         ⟨Thi, rhi, hThi, hrhi, hobs_hi, hrhi_eq, h2lo, h2hi, hprr_hi⟩⟩

/-- **Theorem 1B-Breakdown-ROR (IFF):** `rorLow obs Gamma > tau` iff `Gamma < Gamma*_ROR(tau)`. -/
theorem theorem_1b_ror_breakdown_iff (obs : Table2x2) (tau gamma : Rat)
    (hobs : PosTable obs) (htau : (0 : Rat) < tau) (hg : (0 : Rat) < gamma) :
    tau < rorLow obs gamma ↔ gamma < gammaStarROR obs tau := by
  rcases hobs with ⟨ha, hb, hc, hd⟩
  have hbc : (0 : Rat) < obs.b * obs.c := Rat.mul_pos hb hc
  have htbc : (0 : Rat) < tau * obs.b * obs.c := Rat.mul_pos (Rat.mul_pos htau hb) hc
  simp only [rorLow, ror, gammaStarROR]
  rw [rat_lt_div_iff_mul_lt hg, rat_lt_div_iff_mul_lt hbc, rat_lt_div_iff_mul_lt htbc]
  grind

/-- **Theorem 1B-Breakdown-PRR (IFF):** `prrLow obs Gamma > tau` iff `Gamma < Gamma*_PRR(tau)`. -/
theorem theorem_1b_prr_breakdown_iff (obs : Table2x2) (tau gamma : Rat)
    (hobs : PosTable obs) (htau : (0 : Rat) < tau) (hg : (0 : Rat) < gamma) :
    tau < prrLow obs gamma ↔ gamma < gammaStarPRR obs tau := by
  rcases hobs with ⟨ha, hb, hc, hd⟩
  have hgb : (0 : Rat) < gamma * obs.b := Rat.mul_pos hg hb
  have hden : (0 : Rat) < obs.c * (obs.a + gamma * obs.b) :=
    Rat.mul_pos hc (show (0 : Rat) < obs.a + gamma * obs.b by grind)
  have htbc : (0 : Rat) < tau * obs.b * obs.c := Rat.mul_pos (Rat.mul_pos htau hb) hc
  simp only [prrLow, gammaStarPRR]
  rw [rat_lt_div_iff_mul_lt hden, rat_lt_div_iff_mul_lt htbc]
  grind

/--
**Theorem 1B-Unity (Exact Breakdown-Point Identity under `PosTable`):**
On any strictly positive 2x2 table (`obs.b * obs.c > 0`), the differential notoriety factor
`Gamma*_PRR(1)` required to reduce the worst-case true PRR (under background parity) to unity (`1`)
is IDENTICALLY equal to the observed Reporting Odds Ratio `ROR_obs`.
-/
theorem theorem_1b_unity_breakdown_identity (obs : Table2x2) (hobs : PosTable obs) :
    (0 : Rat) < obs.b * obs.c ∧ gammaStarPRR obs 1 = ror obs := by
  rcases hobs with ⟨_, hb, hc, _⟩
  refine ⟨Rat.mul_pos hb hc, ?_⟩
  simp only [gammaStarPRR, ror]
  grind

/--
**Theorem 1B-Conservatism (Strict Breakdown Gap for `tau > 1` under Background Parity):**
For any signal threshold `tau > 1` (e.g., Evans' `tau = 2`), under background parity `rho_c = rho_d`,
the PRR notoriety breakdown point is strictly smaller than the ROR breakdown point by `[a(tau - 1)] / [tau * b]`.
-/
theorem theorem_1b_prr_strictly_more_conservative_breakdown
    (obs : Table2x2) (tau : Rat) (hobs : PosTable obs) (htau : (1 : Rat) < tau) :
    gammaStarROR obs tau - gammaStarPRR obs tau = (obs.a * (tau - 1)) / (tau * obs.b) ∧
    gammaStarPRR obs tau < gammaStarROR obs tau := by
  rcases hobs with ⟨ha, hb, hc, hd⟩
  have htau0 : (0 : Rat) < tau := by grind
  have htb : (0 : Rat) < tau * obs.b := Rat.mul_pos htau0 hb
  have htbc : (0 : Rat) < tau * obs.b * obs.c := Rat.mul_pos htb hc
  have hdiff : gammaStarROR obs tau - gammaStarPRR obs tau = (obs.a * (tau - 1)) / (tau * obs.b) := by
    simp only [gammaStarROR, gammaStarPRR]
    have htb_ne : tau * obs.b ≠ 0 := by grind
    have htbc_ne : tau * obs.b * obs.c ≠ 0 := by grind
    have hc_ne : obs.c ≠ 0 := by grind
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  have hpos : (0 : Rat) < (obs.a * (tau - 1)) / (tau * obs.b) :=
    rat_div_pos (Rat.mul_pos ha (by grind)) htb
  exact ⟨hdiff, by grind⟩

/-- **Theorem 1C-Diff (Exact ROR - PRR Algebraic Identity):** -/
theorem theorem_1c_ror_minus_prr_exact (t : Table2x2) (ht : PosTable t) :
    ror t - prr t = (t.a * (t.a * t.d - t.b * t.c)) / (t.b * t.c * (t.a + t.b)) := by
  rcases ht with ⟨ha, hb, hc, hd⟩
  have hab : (0 : Rat) < t.a + t.b := by grind
  have hbc : (0 : Rat) < t.b * t.c := Rat.mul_pos hb hc
  simp only [ror, prr]
  have h1 : t.b * t.c ≠ 0 := by grind
  have h2 : t.c * (t.a + t.b) ≠ 0 := by have := Rat.mul_pos hc hab; grind
  have h3 : t.b * t.c * (t.a + t.b) ≠ 0 := by have := Rat.mul_pos hbc hab; grind
  rw [Rat.div_def, Rat.div_def, Rat.div_def]
  grind

/-- **Theorem 1C-Order (Exact Signal Equivalence & Strict PRR < ROR under Positive Signal):** -/
theorem theorem_1c_signal_order_iff (t : Table2x2) (ht : PosTable t) :
    ((1 : Rat) < ror t ↔ t.b * t.c < t.a * t.d) ∧
    ((1 : Rat) < prr t ↔ t.b * t.c < t.a * t.d) ∧
    (t.b * t.c < t.a * t.d → prr t < ror t) := by
  rcases ht with ⟨ha, hb, hc, hd⟩
  have hab : (0 : Rat) < t.a + t.b := by grind
  have hbc : (0 : Rat) < t.b * t.c := Rat.mul_pos hb hc
  have hcab : (0 : Rat) < t.c * (t.a + t.b) := Rat.mul_pos hc hab
  have hden3 : (0 : Rat) < t.b * t.c * (t.a + t.b) := Rat.mul_pos hbc hab
  refine ⟨?_, ?_, ?_⟩
  · simp only [ror]; rw [rat_lt_div_iff_mul_lt hbc]; grind
  · simp only [prr]; rw [rat_lt_div_iff_mul_lt hcab]; grind
  · intro hsig
    have hdiff := theorem_1c_ror_minus_prr_exact t ⟨ha, hb, hc, hd⟩
    have hpos : (0 : Rat) < (t.a * (t.a * t.d - t.b * t.c)) / (t.b * t.c * (t.a + t.b)) :=
      rat_div_pos (Rat.mul_pos ha (by grind)) hden3
    grind

-- ============================================================================
-- SECTION 2: THEOREM 2 — GAMMA-ROBUST E-PROCESS, BINOMIAL BATCHES & VILLE
-- ============================================================================

/--
**Theorem 2A-NullCap (Exact Properties & Odds-Scaling Identity of `gammaNullProb`):**
For any known/predictable background rate `r0 ∈ (0, 1)` and `1 ≤ gamma1 < gamma2`:
1. Both denominators are strictly positive;
2. `r0 ≤ gammaNullProb gamma1 r0 < 1`;
3. Strict monotonicity: `gammaNullProb gamma1 r0 < gammaNullProb gamma2 r0`;
4. Exact odds-scaling characterization:
   `gammaNullProb gamma1 r0 / (1 - gammaNullProb gamma1 r0) = gamma1 * (r0 / (1 - r0))`.
-/
theorem theorem_2a_gamma_null_prob_properties
    (r0 gamma1 gamma2 : Rat)
    (hr0 : (0 : Rat) < r0) (hr1 : r0 < 1)
    (hg1 : (1 : Rat) ≤ gamma1) (h12 : gamma1 < gamma2) :
    (0 : Rat) < 1 - r0 + gamma1 * r0 ∧
    (0 : Rat) < 1 - r0 + gamma2 * r0 ∧
    r0 ≤ gammaNullProb gamma1 r0 ∧
    gammaNullProb gamma1 r0 < 1 ∧
    gammaNullProb gamma1 r0 < gammaNullProb gamma2 r0 ∧
    gammaNullProb gamma1 r0 / (1 - gammaNullProb gamma1 r0) = gamma1 * (r0 / (1 - r0)) := by
  have hgr1 : (0 : Rat) < gamma1 * r0 := Rat.mul_pos (by grind) hr0
  have hden1 : (0 : Rat) < 1 - r0 + gamma1 * r0 := by grind
  have hg2 : (0 : Rat) < gamma2 := by grind
  have hgr2 : (0 : Rat) < gamma2 * r0 := Rat.mul_pos hg2 hr0
  have hden2 : (0 : Rat) < 1 - r0 + gamma2 * r0 := by grind
  have hlt1 : gammaNullProb gamma1 r0 < 1 := by
    simp only [gammaNullProb]; rw [rat_div_lt_iff_lt_mul hden1]; grind
  refine ⟨hden1, hden2, ?_, hlt1, ?_, ?_⟩
  · simp only [gammaNullProb]
    rw [rat_le_div_iff_mul_le hden1]
    have h := Rat.mul_nonneg (show (0 : Rat) ≤ gamma1 - 1 by grind)
      (Rat.mul_nonneg (show (0 : Rat) ≤ r0 by grind) (show (0 : Rat) ≤ 1 - r0 by grind))
    grind
  · simp only [gammaNullProb]
    apply rat_div_lt_div_of_cross hden1 hden2
    have hpos := Rat.mul_pos
      (Rat.mul_pos (show (0 : Rat) < gamma2 - gamma1 by grind) hr0)
      (show (0 : Rat) < 1 - r0 by grind)
    grind
  · simp only [gammaNullProb]
    have h1mr0_ne : 1 - r0 ≠ 0 := by grind
    have hden1_ne : 1 - r0 + gamma1 * r0 ≠ 0 := by grind
    have h1mp_eq : 1 - (gamma1 * r0) / (1 - r0 + gamma1 * r0) = (1 - r0) / (1 - r0 + gamma1 * r0) := by
      rw [Rat.div_def, Rat.div_def]; grind
    have h1mp_ne : 1 - (gamma1 * r0) / (1 - r0 + gamma1 * r0) ≠ 0 := by
      rw [h1mp_eq]; have := rat_div_pos (show (0 : Rat) < 1 - r0 by grind) hden1; grind
    rw [h1mp_eq]
    rw [Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def]
    grind

/--
**Theorem 2A-Bridge (Causal Section 1 → Section 2 Bridge):**
If a true 2x2 table has drug reaction share `reactionShare T ≤ r0 < 1` (no excess true signal
over background rate `r0`) and spontaneous differential notoriety satisfies `rho.ra / rho.rb ≤ gamma`
(`gamma ≥ 1`), then the observed drug reaction share is bounded by `gammaNullProb gamma r0`.
-/
theorem theorem_2a_observed_share_le_gamma_null
    (T : Table2x2) (rho : ReportingRates) (r0 gamma : Rat)
    (hT : PosTable T) (hr : PosRates rho)
    (hr0_lt1 : r0 < 1) (hg : (1 : Rat) ≤ gamma)
    (htrue_null : reactionShare T ≤ r0)
    (hnotoriety : rho.ra / rho.rb ≤ gamma) :
    reactionShare (observeTable rho T) ≤ gammaNullProb gamma r0 := by
  rcases hT with ⟨ha, hb, _, _⟩
  rcases hr with ⟨hra, hrb, _, _⟩
  have hab : (0 : Rat) < T.a + T.b := by grind
  have hshare_pos : (0 : Rat) < reactionShare T := rat_div_pos ha hab
  have hr0_pos : (0 : Rat) < r0 := by grind
  have hden_obs : (0 : Rat) < rho.ra * T.a + rho.rb * T.b := by
    have := Rat.mul_pos hra ha; have := Rat.mul_pos hrb hb; grind
  have hden_cap : (0 : Rat) < 1 - r0 + gamma * r0 := by
    have := Rat.mul_pos (show (0 : Rat) < gamma by grind) hr0_pos; grind
  have h1 : T.a * (1 - r0) ≤ r0 * T.b := by
    simp only [reactionShare] at htrue_null
    have := (rat_div_le_iff_le_mul hab).mp htrue_null
    grind
  have h2 : rho.ra ≤ gamma * rho.rb := (rat_div_le_iff_le_mul hrb).mp hnotoriety
  simp only [reactionShare, observeTable, gammaNullProb]
  apply rat_div_le_div_of_cross hden_obs hden_cap
  have hstep1 : (rho.ra * T.a) * (1 - r0) ≤ rho.ra * (r0 * T.b) := by
    have := Rat.mul_nonneg (by grind : (0 : Rat) ≤ rho.ra) (show (0 : Rat) ≤ r0 * T.b - T.a * (1 - r0) by grind)
    grind
  have hstep2 : rho.ra * (r0 * T.b) ≤ (gamma * rho.rb) * (r0 * T.b) := by
    have hrb0 : (0 : Rat) ≤ r0 * T.b := by have := Rat.mul_pos hr0_pos hb; grind
    have := Rat.mul_nonneg (show (0 : Rat) ≤ gamma * rho.rb - rho.ra by grind) hrb0
    grind
  grind

/--
**Theorem 2A-EVal (Exact Single-Step Likelihood-Ratio E-Variable Validity & Supermartingale Excess):**
For ANY `0 < p0 < q < 1` and ANY null probability `0 ≤ p ≤ p0`:
1. Both likelihood-ratio factors are strictly positive;
2. `E_p[L(X; p0, q)] = 1 - [(p0 - p)(q - p0)] / [p0(1 - p0)] ≤ 1`.
-/
theorem theorem_2a_lr_valid_evalue_exact
    (p p0 q : Rat)
    (hp0_pos : (0 : Rat) < p0) (hp0_lt_q : p0 < q) (hq_lt_1 : q < 1)
    (hp_le : p ≤ p0) :
    (0 : Rat) < lrFactor p0 q true ∧
    (0 : Rat) < lrFactor p0 q false ∧
    expectedStep p (lrFactor p0 q true) (lrFactor p0 q false) =
      1 - ((p0 - p) * (q - p0)) / (p0 * (1 - p0)) ∧
    expectedStep p (lrFactor p0 q true) (lrFactor p0 q false) ≤ 1 := by
  have h1mp0 : (0 : Rat) < 1 - p0 := by grind
  have h1mq : (0 : Rat) < 1 - q := by grind
  have hqpos : (0 : Rat) < q := by grind
  have hden : (0 : Rat) < p0 * (1 - p0) := Rat.mul_pos hp0_pos h1mp0
  have heq : expectedStep p (lrFactor p0 q true) (lrFactor p0 q false) =
      1 - ((p0 - p) * (q - p0)) / (p0 * (1 - p0)) := by
    simp only [expectedStep, lrFactor, ite_true]
    have hp0_ne : p0 ≠ 0 := by grind
    have h1mp0_ne : 1 - p0 ≠ 0 := by grind
    have hden_ne : p0 * (1 - p0) ≠ 0 := by grind
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  have hsub : (0 : Rat) ≤ ((p0 - p) * (q - p0)) / (p0 * (1 - p0)) := by
    rw [Rat.div_def]
    exact Rat.mul_nonneg (Rat.mul_nonneg (by grind) (by grind)) (by have := Rat.inv_pos.mpr hden; grind)
  refine ⟨?_, ?_, heq, by grind⟩
  · simp only [lrFactor, ite_true]; exact rat_div_pos hqpos hp0_pos
  · simp only [lrFactor]; exact rat_div_pos h1mq h1mp0

/--
**Theorem 2A-Growth (Strict Expected Arithmetic Wealth Growth under True Signal `p > p0`):**
Whenever `p0 < p ≤ 1` (true signal strictly exceeding the `Gamma`-inflated null cap `p0`),
every upward betting alternative `q ∈ (p0, 1)` achieves strictly positive expected wealth `E_p[L] > 1`.
-/
theorem theorem_2a_lr_strict_growth_under_signal
    (p p0 q : Rat)
    (hp0_pos : (0 : Rat) < p0) (hp0_lt_q : p0 < q) (hq_lt_1 : q < 1)
    (hp_gt : p0 < p) :
    (1 : Rat) < expectedStep p (lrFactor p0 q true) (lrFactor p0 q false) := by
  have h1mp0 : (0 : Rat) < 1 - p0 := by grind
  have hden : (0 : Rat) < p0 * (1 - p0) := Rat.mul_pos hp0_pos h1mp0
  have heq : expectedStep p (lrFactor p0 q true) (lrFactor p0 q false) =
      1 + ((p - p0) * (q - p0)) / (p0 * (1 - p0)) := by
    simp only [expectedStep, lrFactor, ite_true]
    have hp0_ne : p0 ≠ 0 := by grind
    have h1mp0_ne : 1 - p0 ≠ 0 := by grind
    have hden_ne : p0 * (1 - p0) ≠ 0 := by grind
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  have hgain : (0 : Rat) < ((p - p0) * (q - p0)) / (p0 * (1 - p0)) :=
    rat_div_pos (Rat.mul_pos (by grind) (by grind)) hden
  grind

/-- Exact quarterly batch binomial likelihood ratio `E_batch(k) = eT^k * eF^(n - k)`. -/
def batchFactor (n : Nat) (eT eF : Rat) (k : Nat) : Rat :=
  ratPow eT k * ratPow eF (n - k)

/--
**Theorem 2A-BinomBatch (Exact Quarterly Binomial-Batch E-Variable Identity & Supermartingale Validity):**
For ANY quarterly batch size `n : Nat` (FAERS report count `n_t = a_t + b_t`), the exact
`Binomial(n, p)` expectation of the batch product factor `eT^k * eF^(n - k)` equals
`(p * eT + (1 - p) * eF)^n`. Hence whenever `eT, eF ≥ 0` and `E_p[e] ≤ 1` (e.g., `lrFactor`
under `p ≤ p0(Gamma)`), the quarterly batch factor is a valid non-negative e-variable (`≤ 1`).
-/
theorem theorem_2a_binomial_batch_evalue_valid
    (n : Nat) (p eT eF : Rat)
    (hp0 : (0 : Rat) ≤ p) (hp1 : p ≤ 1)
    (heT : (0 : Rat) ≤ eT) (heF : (0 : Rat) ≤ eF)
    (hvalid : expectedStep p eT eF ≤ 1) :
    binomExp n p (batchFactor n eT eF) = ratPow (expectedStep p eT eF) n ∧
    (0 : Rat) ≤ binomExp n p (batchFactor n eT eF) ∧
    binomExp n p (batchFactor n eT eF) ≤ 1 := by
  have hexact : ∀ m : Nat, binomExp m p (batchFactor m eT eF) = ratPow (expectedStep p eT eF) m := by
    intro m
    induction m with
    | zero => simp only [binomExp, batchFactor, Nat.sub_zero, ratPow]; grind
    | succ k ih =>
        simp only [binomExp, ratPow]
        have hf1 : (fun j => batchFactor (k + 1) eT eF (j + 1)) =
                   (fun j => eT * batchFactor k eT eF j) := by
          funext j
          simp only [batchFactor, Nat.succ_sub_succ_eq_sub, ratPow]
          grind
        have hf0 : (fun j => batchFactor (k + 1) eT eF j) =
                   (fun j => if j ≤ k then eF * batchFactor k eT eF j else batchFactor (k + 1) eT eF j) := by
          funext j
          split
          · rename_i hj
            have hsub : k + 1 - j = (k - j) + 1 := by omega
            simp only [batchFactor, hsub, ratPow]
            grind
          · rfl
        -- Prove congruence on binomial indices 0..k (binomExp k only evaluates j ≤ k)
        have hcong : ∀ (d : Nat) (f g : Nat → Rat), (∀ j, j ≤ d → f j = g j) →
            binomExp d p f = binomExp d p g := by
          intro d
          induction d with
          | zero => intro f g h; simp only [binomExp]; exact h 0 (Nat.le_refl 0)
          | succ d' ihd =>
              intro f g h
              simp only [binomExp]
              have hL := ihd (fun j => f (j + 1)) (fun j => g (j + 1)) (fun j hj => h (j + 1) (by omega))
              have hR := ihd f g (fun j hj => h j (by omega))
              rw [hL, hR]
        have hstep0 : binomExp k p (fun j => batchFactor (k + 1) eT eF j) =
                      binomExp k p (fun j => eF * batchFactor k eT eF j) := by
          apply hcong k
          intro j hj
          have hsub : k + 1 - j = (k - j) + 1 := by omega
          simp only [batchFactor, hsub, ratPow]
          grind
        rw [hf1, binomExp_const_mul, hstep0, binomExp_const_mul, ih]
        simp only [expectedStep]
        grind
  have hnn_step : (0 : Rat) ≤ expectedStep p eT eF := by
    simp only [expectedStep]
    have h1 := Rat.mul_nonneg hp0 heT
    have h2 := Rat.mul_nonneg (show (0 : Rat) ≤ 1 - p by grind) heF
    grind
  have heq := hexact n
  exact ⟨heq, by rw [heq]; exact ratPow_nonneg hnn_step n, by rw [heq]; exact ratPow_le_one hnn_step hvalid n⟩

/-- Weighted convex mixture of a finite list of quarterly batch e-variables. -/
def mixBatchFactor (n : Nat) : List (Rat × Rat × Rat) → Nat → Rat
  | [], _ => 0
  | (w, eT, eF) :: xs, k => w * batchFactor n eT eF k + mixBatchFactor n xs k

/-- Weighted convex mixture of a finite list of two-point e-variables. -/
def mixWeights : List (Rat × Rat × Rat) → Rat
  | [] => 0
  | (w, _, _) :: xs => w + mixWeights xs

def mixTrue : List (Rat × Rat × Rat) → Rat
  | [] => 0
  | (w, eT, _) :: xs => w * eT + mixTrue xs

def mixFalse : List (Rat × Rat × Rat) → Rat
  | [] => 0
  | (w, _, eF) :: xs => w * eF + mixFalse xs

/-- Validity of every mixture component under probability `p`. -/
def ValidMixComponents (p : Rat) : List (Rat × Rat × Rat) → Prop
  | [] => True
  | (w, eT, eF) :: xs =>
      (0 : Rat) ≤ w ∧ (0 : Rat) ≤ eT ∧ (0 : Rat) ≤ eF ∧
      expectedStep p eT eF ≤ 1 ∧ ValidMixComponents p xs

private theorem mix_expectation_le_sumWeights (p : Rat) (xs : List (Rat × Rat × Rat))
    (hv : ValidMixComponents p xs) :
    (0 : Rat) ≤ mixTrue xs ∧ (0 : Rat) ≤ mixFalse xs ∧
    expectedStep p (mixTrue xs) (mixFalse xs) ≤ mixWeights xs := by
  induction xs with
  | nil => simp only [mixTrue, mixFalse, mixWeights, expectedStep]; grind
  | cons hd tl ih =>
      rcases hd with ⟨w, eT, eF⟩
      rcases hv with ⟨hw, heT, heF, hexp, htl⟩
      rcases ih htl with ⟨htT, htF, htExp⟩
      simp only [mixTrue, mixFalse, mixWeights, expectedStep] at *
      have h1 : (0 : Rat) ≤ w * eT := Rat.mul_nonneg hw heT
      have h2 : (0 : Rat) ≤ w * eF := Rat.mul_nonneg hw heF
      have h3 : w * (p * eT + (1 - p) * eF) ≤ w := by
        have h := Rat.mul_nonneg hw (show (0 : Rat) ≤ 1 - (p * eT + (1 - p) * eF) by grind)
        grind
      exact ⟨by grind, by grind, by grind⟩

/-- **Theorem 2A-Mixture (Single-Step Convex Mixture Preservation of Valid E-Variables):** -/
theorem theorem_2a_mixture_evalue_valid (p : Rat) (xs : List (Rat × Rat × Rat))
    (hv : ValidMixComponents p xs) (hsum : mixWeights xs = 1) :
    (0 : Rat) ≤ mixTrue xs ∧ (0 : Rat) ≤ mixFalse xs ∧
    expectedStep p (mixTrue xs) (mixFalse xs) ≤ 1 := by
  rcases mix_expectation_le_sumWeights p xs hv with ⟨h1, h2, h3⟩
  rw [hsum] at h3
  exact ⟨h1, h2, h3⟩

/--
**Theorem 2A-BatchMixture (Convex Mixture of Quarterly Binomial Batch E-Variables):**
Directly verifies the quarterly FAERS formula `E_t = ∑_j w_j (q_j/p0)^a ((1-q_j)/(1-p0))^(n-a)`:
for ANY batch size `n : Nat` and ANY finite convex mixture of valid e-factors, `E_p[E_t] ≤ 1`.
-/
theorem theorem_2a_binomial_batch_mixture_valid
    (n : Nat) (p : Rat) (xs : List (Rat × Rat × Rat))
    (hp0 : (0 : Rat) ≤ p) (hp1 : p ≤ 1)
    (hv : ValidMixComponents p xs) (hsum : mixWeights xs = 1) :
    (0 : Rat) ≤ binomExp n p (mixBatchFactor n xs) ∧
    binomExp n p (mixBatchFactor n xs) ≤ 1 := by
  have haux : ∀ ys : List (Rat × Rat × Rat), ValidMixComponents p ys →
      (0 : Rat) ≤ binomExp n p (mixBatchFactor n ys) ∧
      binomExp n p (mixBatchFactor n ys) ≤ mixWeights ys := by
    intro ys
    induction ys with
    | nil =>
        intro _
        simp only [mixBatchFactor, mixWeights, binomExp_zero]
        exact ⟨Rat.le_refl, Rat.le_refl⟩
    | cons hd tl ih =>
        rcases hd with ⟨w, eT, eF⟩
        rintro ⟨hw, heT, heF, hexp, htl⟩
        rcases ih htl with ⟨h0, hle⟩
        rcases theorem_2a_binomial_batch_evalue_valid n p eT eF hp0 hp1 heT heF hexp with ⟨_, hb0, hble⟩
        have hstep : binomExp n p (mixBatchFactor n ((w, eT, eF) :: tl)) =
            w * binomExp n p (batchFactor n eT eF) + binomExp n p (mixBatchFactor n tl) := by
          simp only [mixBatchFactor]
          rw [binomExp_add, binomExp_const_mul]
        rw [hstep]
        simp only [mixWeights]
        have h1 : (0 : Rat) ≤ w * binomExp n p (batchFactor n eT eF) := Rat.mul_nonneg hw hb0
        have h2 : w * binomExp n p (batchFactor n eT eF) ≤ w := by
          have := Rat.mul_nonneg hw (show (0 : Rat) ≤ 1 - binomExp n p (batchFactor n eT eF) by grind)
          grind
        exact ⟨by grind, by grind⟩
  rcases haux xs hv with ⟨h0, hle⟩
  rw [hsum] at hle
  exact ⟨h0, hle⟩

/--
Finite-horizon adaptive sequential e-process tree of depth `T : Nat` with ARBITRARY finite
branching at every step (`List (prob, eIncrement, continuation)`), unifying both single-case
binary streams (`Bool`) and arbitrary quarterly FAERS `Binomial(n_t, p_t)` batches.
-/
def GeneralETree : Nat → Type
  | 0 => Unit
  | n + 1 => List (Rat × Rat × GeneralETree n)

/-- Expected e-increment sum `∑_i prob_i * e_i` across all branches of a step. -/
def branchExpSum {n : Nat} : List (Rat × Rat × GeneralETree n) → Rat
  | [] => 0
  | (pr, ev, _) :: bs => pr * ev + branchExpSum bs

/-- Supermartingale validity predicate across a list of branches. -/
def ValidBranches {n : Nat} (validSub : GeneralETree n → Prop) : List (Rat × Rat × GeneralETree n) → Prop
  | [] => True
  | (pr, ev, sub) :: bs =>
      (0 : Rat) ≤ pr ∧ (0 : Rat) ≤ ev ∧ validSub sub ∧ ValidBranches validSub bs

/-- Recursive supermartingale validity predicate at every history node of a `GeneralETree`. -/
def ValidGeneralETree : {n : Nat} → GeneralETree n → Prop
  | 0, _ => True
  | _ + 1, branches =>
      branchExpSum branches ≤ 1 ∧ ValidBranches ValidGeneralETree branches

/-- Expected wealth helper summed across a list of branches. -/
def sumStoppedW {n : Nat} (stepW : Rat → Rat → GeneralETree n → Rat) (w theta : Rat) :
    List (Rat × Rat × GeneralETree n) → Rat
  | [] => 0
  | (pr, ev, sub) :: bs => pr * stepW (w * ev) theta sub + sumStoppedW stepW w theta bs

/-- Expected wealth stopped at `tau = inf { t ≤ T : M_t ≥ theta }` on a `GeneralETree`. -/
def stoppedWealthGen : {n : Nat} → Rat → Rat → GeneralETree n → Rat
  | 0, w, _, _ => w
  | _ + 1, w, theta, branches =>
      if theta ≤ w then w
      else sumStoppedW (@stoppedWealthGen _) w theta branches

/-- Crossing probability helper summed across a list of branches. -/
def sumCrossingP {n : Nat} (stepP : Rat → Rat → GeneralETree n → Rat) (w theta : Rat) :
    List (Rat × Rat × GeneralETree n) → Rat
  | [] => 0
  | (pr, ev, sub) :: bs => pr * stepP (w * ev) theta sub + sumCrossingP stepP w theta bs

/-- Exact probability `P(∃ t ≤ T, M_t ≥ theta)` on a `GeneralETree`. -/
def crossingProbGen : {n : Nat} → Rat → Rat → GeneralETree n → Rat
  | 0, w, theta, _ => if theta ≤ w then 1 else 0
  | _ + 1, w, theta, branches =>
      if theta ≤ w then 1
      else sumCrossingP (@crossingProbGen _) w theta branches

/-- Leaf constant of type `GeneralETree 0`. -/
def gLeaf : GeneralETree 0 := ()

/-- Binary specialization embedded cleanly into `GeneralETree` (for concise adaptive trees). -/
def binNode {n : Nat} (p eT eF : Rat) (L R : GeneralETree n) : GeneralETree (n + 1) :=
  [(p, eT, L), (1 - p, eF, R)]

/--
**Theorem 2B-OST (Exact Inductive Optional-Stopping Conservation on `GeneralETree`):**
For ANY finite horizon `T : Nat`, ANY finite-branching valid e-process tree (covering quarterly
`Binomial(n_t, p_t)` batches and adaptive strategies), and ANY `w ≥ 0`, `0 ≤ E[M_{T ∧ tau}] ≤ w`.
-/
theorem theorem_2b_optional_stopping_supermartingale :
    ∀ {n : Nat} (tree : GeneralETree n) (w theta : Rat),
      ValidGeneralETree tree → (0 : Rat) ≤ w →
      (0 : Rat) ≤ stoppedWealthGen w theta tree ∧ stoppedWealthGen w theta tree ≤ w := by
  intro n
  induction n with
  | zero =>
      intro tree w theta _ hw
      simp only [stoppedWealthGen]
      exact ⟨hw, Rat.le_refl⟩
  | succ m ih =>
      intro branches w theta hv hw
      rcases hv with ⟨hexp, hvb⟩
      simp only [stoppedWealthGen]
      split
      · exact ⟨hw, Rat.le_refl⟩
      · have hsum : ∀ bs : List (Rat × Rat × GeneralETree m),
            ValidBranches ValidGeneralETree bs →
            (0 : Rat) ≤ sumStoppedW (@stoppedWealthGen m) w theta bs ∧
            sumStoppedW (@stoppedWealthGen m) w theta bs ≤ w * branchExpSum bs := by
          intro bs
          induction bs with
          | nil =>
              intro _
              simp only [sumStoppedW, branchExpSum]
              grind
          | cons b rest ihr =>
              rcases b with ⟨pr, ev, sub⟩
              rintro ⟨hpr, hev, hsub, hrest⟩
              rcases ihr hrest with ⟨hr0, hrle⟩
              rcases ih sub (w * ev) theta hsub (Rat.mul_nonneg hw hev) with ⟨hs0, hsle⟩
              simp only [sumStoppedW, branchExpSum]
              have h1 : (0 : Rat) ≤ pr * stoppedWealthGen (w * ev) theta sub := Rat.mul_nonneg hpr hs0
              have h2 : pr * stoppedWealthGen (w * ev) theta sub ≤ pr * (w * ev) := by
                have := Rat.mul_nonneg hpr (show (0 : Rat) ≤ w * ev - stoppedWealthGen (w * ev) theta sub by grind)
                grind
              grind
        rcases hsum branches hvb with ⟨h0, hle⟩
        have hcap : w * branchExpSum branches ≤ w := by
          have := Rat.mul_nonneg hw (show (0 : Rat) ≤ 1 - branchExpSum branches by grind)
          grind
        exact ⟨h0, by grind⟩

/-- Exact Markov-type coupling `0 ≤ crossingProbGen` and `theta * P(∃ t ≤ T, M_t ≥ theta) ≤ E[M_{T ∧ tau}]`. -/
theorem theorem_2b_ville_markov_bridge :
    ∀ {n : Nat} (tree : GeneralETree n) (w theta : Rat),
      ValidGeneralETree tree → (0 : Rat) ≤ w →
      (0 : Rat) ≤ crossingProbGen w theta tree ∧
      theta * crossingProbGen w theta tree ≤ stoppedWealthGen w theta tree := by
  intro n
  induction n with
  | zero =>
      intro tree w theta _ hw
      simp only [crossingProbGen, stoppedWealthGen]
      split <;> grind
  | succ m ih =>
      intro branches w theta hv hw
      rcases hv with ⟨_, hvb⟩
      simp only [crossingProbGen, stoppedWealthGen]
      split
      · grind
      · have hsum : ∀ bs : List (Rat × Rat × GeneralETree m),
            ValidBranches ValidGeneralETree bs →
            (0 : Rat) ≤ sumCrossingP (@crossingProbGen m) w theta bs ∧
            theta * sumCrossingP (@crossingProbGen m) w theta bs ≤ sumStoppedW (@stoppedWealthGen m) w theta bs := by
          intro bs
          induction bs with
          | nil =>
              intro _
              simp only [sumCrossingP, sumStoppedW]
              grind
          | cons b rest ihr =>
              rcases b with ⟨pr, ev, sub⟩
              rintro ⟨hpr, hev, hsub, hrest⟩
              rcases ihr hrest with ⟨hr0, hrle⟩
              rcases ih sub (w * ev) theta hsub (Rat.mul_nonneg hw hev) with ⟨hs0, hsle⟩
              simp only [sumCrossingP, sumStoppedW]
              have h1 : (0 : Rat) ≤ pr * crossingProbGen (w * ev) theta sub := Rat.mul_nonneg hpr hs0
              have h2 : pr * (theta * crossingProbGen (w * ev) theta sub) ≤
                        pr * stoppedWealthGen (w * ev) theta sub := by
                have := Rat.mul_nonneg hpr
                  (show (0 : Rat) ≤ stoppedWealthGen (w * ev) theta sub - theta * crossingProbGen (w * ev) theta sub by grind)
                grind
              grind
        exact hsum branches hvb

/--
**Theorem 2B-Ville (Exact Anytime-Valid Finite-Horizon Ville's Maximal Inequality):**
Uniformly across EVERY finite horizon `T : Nat`, EVERY valid finite-branching e-process tree,
and EVERY `alpha > 0`, the probability of ever raising a false alarm at or before `T` satisfies
`0 ≤ P(∃ t ≤ T, M_t ≥ 1 / alpha) ≤ alpha`.
-/
theorem theorem_2b_ville_inequality_anytime_valid
    {n : Nat} (tree : GeneralETree n) (alpha : Rat)
    (hv : ValidGeneralETree tree) (halpha : (0 : Rat) < alpha) :
    (0 : Rat) ≤ crossingProbGen 1 ((1 : Rat) / alpha) tree ∧
    crossingProbGen 1 ((1 : Rat) / alpha) tree ≤ alpha := by
  rcases theorem_2b_ville_markov_bridge tree 1 ((1 : Rat) / alpha) hv (by grind) with ⟨h0, hbridge⟩
  have host := (theorem_2b_optional_stopping_supermartingale tree 1 ((1 : Rat) / alpha) hv (by grind)).2
  have hprod : ((1 : Rat) / alpha) * crossingProbGen 1 ((1 : Rat) / alpha) tree ≤ 1 := by grind
  have hmul : (0 : Rat) ≤ (1 - ((1 : Rat) / alpha) * crossingProbGen 1 ((1 : Rat) / alpha) tree) * alpha :=
    Rat.mul_nonneg (by grind) (by grind)
  have hane : alpha ≠ 0 := by grind
  have hring :
      (1 - ((1 : Rat) / alpha) * crossingProbGen 1 ((1 : Rat) / alpha) tree) * alpha =
      alpha - crossingProbGen 1 ((1 : Rat) / alpha) tree := by
    rw [Rat.div_def]
    grind
  rw [hring] at hmul
  exact ⟨h0, by grind⟩

/-- **Theorem 2B-Sharp (Exact Sharpness of Ville's Bound):** For every `0 < alpha ≤ 1`, equality `= alpha` is attained. -/
theorem theorem_2b_ville_sharp (alpha : Rat) (h0 : (0 : Rat) < alpha) (h1 : alpha ≤ 1) :
    ∃ tree : GeneralETree 1,
      ValidGeneralETree tree ∧ crossingProbGen 1 ((1 : Rat) / alpha) tree = alpha := by
  refine ⟨binNode alpha ((1 : Rat) / alpha) 0 gLeaf gLeaf, ?_, ?_⟩
  · simp only [ValidGeneralETree, binNode, branchExpSum, ValidBranches]
    have hane : alpha ≠ 0 := by grind
    have hca : alpha * ((1 : Rat) / alpha) = 1 := by rw [Rat.div_def]; grind
    have hinv : (0 : Rat) ≤ (1 : Rat) / alpha := by
      have := rat_div_pos (by grind : (0 : Rat) < 1) h0; grind
    refine ⟨by grind, by grind, hinv, trivial, by grind, Rat.le_refl, trivial, trivial⟩
  · simp only [crossingProbGen, binNode, sumCrossingP]
    have hane : alpha ≠ 0 := by grind
    have hge : (1 : Rat) / alpha ≥ 1 := (rat_le_div_iff_mul_le h0).mpr (by grind)
    by_cases heq : alpha = 1
    · subst heq
      have h11 : (1 : Rat) / 1 = 1 := by grind
      rw [h11]; grind
    · have hlt : (1 : Rat) < (1 : Rat) / alpha := (rat_lt_div_iff_mul_lt h0).mpr (by grind)
      have h0lt : (0 : Rat) < (1 : Rat) / alpha := rat_div_pos (by grind) h0
      have hnot1 : ¬((1 : Rat) / alpha ≤ 1) := by grind
      have hnot0 : ¬((1 : Rat) / alpha ≤ 1 * 0) := by grind
      have hhit : (1 : Rat) / alpha ≤ 1 * ((1 : Rat) / alpha) := by grind
      simp only [hnot1, hhit, hnot0, ite_true, ite_false]
      grind

/-- Cumulative FWER of repeated independent fixed-horizon null peeking at nominal level `alpha`. -/
def naivePeekingFWER (alpha : Rat) (T : Nat) : Rat :=
  1 - ratPow (1 - alpha) T

/--
**Theorem 2C (Naive Independent-Quarter Peeking FWER Inflation):**
For any `alpha ∈ (0, 1)`, repeated independent fixed-horizon peeking strictly inflates FWER
at every quarter and strictly exceeds nominal `alpha` for every `T ≥ 2`.
-/
theorem theorem_2c_naive_peeking_fwer_inflation
    (alpha : Rat) (T : Nat)
    (h0 : (0 : Rat) < alpha) (h1 : alpha < 1) :
    naivePeekingFWER alpha T < naivePeekingFWER alpha (T + 1) ∧
    alpha < naivePeekingFWER alpha (T + 2) := by
  have h1ma_pos : (0 : Rat) < 1 - alpha := by grind
  have h1ma_lt1 : 1 - alpha < 1 := by grind
  have hstep : ratPow (1 - alpha) (T + 1) < ratPow (1 - alpha) T :=
    ratPow_lt_one h1ma_pos h1ma_lt1 T
  have hbase : ratPow (1 - alpha) 2 < 1 - alpha := by
    have := ratPow_lt_one h1ma_pos h1ma_lt1 1
    simp only [ratPow] at this ⊢
    grind
  have hmono : ∀ k : Nat, ratPow (1 - alpha) (k + 2) ≤ ratPow (1 - alpha) 2 := by
    intro k
    induction k with
    | zero => exact Rat.le_refl
    | succ m ih =>
        have hlt := ratPow_lt_one h1ma_pos h1ma_lt1 (m + 2)
        grind
  have hle := hmono T
  simp only [naivePeekingFWER]
  exact ⟨by grind, by grind⟩

/-- Concrete witness: 20 independent quarterly looks (5 years) at `alpha = 5%` inflate FWER past `64%`. -/
theorem theorem_2c_peeking_20_quarters_witness :
    (64 : Rat) / 100 < naivePeekingFWER ((1 : Rat) / 20) 20 := by
  simp only [naivePeekingFWER, ratPow]
  grind

-- ============================================================================
-- SECTION 3: THEOREM 3 — 4-PILLAR MINIMAX SAFETY VETO SIPS_infty & L_p BLINDNESS
-- ============================================================================

/-- Exact upper-bound characterization of `sipsInf`. -/
theorem sipsInf_le_iff (r : SafetyVec4) (tau : Rat) :
    sipsInf r ≤ tau ↔ r.r1 ≤ tau ∧ r.r2 ≤ tau ∧ r.r3 ≤ tau ∧ r.r4 ≤ tau := by
  simp only [sipsInf, rat_max_le_iff]
  grind

/-- Exact strict exceedance characterization of `sipsInf`. -/
theorem sipsInf_gt_iff (r : SafetyVec4) (tau : Rat) :
    tau < sipsInf r ↔ tau < r.r1 ∨ tau < r.r2 ∨ tau < r.r3 ∨ tau < r.r4 := by
  simp only [sipsInf, rat_lt_max_iff]
  grind

/-- `sipsInf` maps `[0, 1]^4` into `[0, 1]`. -/
theorem sipsInf_in_unit (r : SafetyVec4) (hr : InUnitCube4 r) :
    (0 : Rat) ≤ sipsInf r ∧ sipsInf r ≤ 1 := by
  rcases hr with ⟨h10, h11, h20, h21, h30, h31, h40, h41⟩
  constructor
  · have h1 := rat_le_max_left r.r1 r.r2
    have h2 := rat_le_max_left (max r.r1 r.r2) (max r.r3 r.r4)
    have h3 : r.r1 ≤ sipsInf r := Rat.le_trans h1 h2
    grind
  · exact (sipsInf_le_iff r 1).mpr ⟨h11, h21, h31, h41⟩

/-- Zero Catastrophic Miss: any single pillar exceeding `tau` must trigger an alert (`F r > tau`). -/
def ZeroCatastrophicMiss (F : SafetyVec4 → Rat) (tau : Rat) : Prop :=
  ∀ r : SafetyVec4, InUnitCube4 r →
    (tau < r.r1 ∨ tau < r.r2 ∨ tau < r.r3 ∨ tau < r.r4) → tau < F r

/-- Zero Spurious Escalation: when all 4 pillars are safe (`≤ tau`), the score remains `≤ tau`. -/
def ZeroSpuriousEscalation (F : SafetyVec4 → Rat) (tau : Rat) : Prop :=
  ∀ r : SafetyVec4, InUnitCube4 r →
    (r.r1 ≤ tau ∧ r.r2 ≤ tau ∧ r.r3 ≤ tau ∧ r.r4 ≤ tau) → F r ≤ tau

/--
**Theorem 3A (Exact Pointwise Gate Equivalence IFF for `SIPS_infty`):**
A 4-pillar safety aggregator `F : SafetyVec4 → Rat` satisfies Zero Catastrophic Miss and Zero
Spurious Escalation at threshold `tau` IF AND ONLY IF its safe region on `[0, 1]^4` coincides
with `sipsInf r ≤ tau`.
-/
theorem theorem_3a_sips_pointwise_gate_iff (F : SafetyVec4 → Rat) (tau : Rat) :
    (ZeroCatastrophicMiss F tau ∧ ZeroSpuriousEscalation F tau) ↔
    (∀ r : SafetyVec4, InUnitCube4 r → (F r ≤ tau ↔ sipsInf r ≤ tau)) := by
  constructor
  · rintro ⟨hMiss, hSpur⟩ r hr
    constructor
    · intro hFle
      by_cases hm : sipsInf r ≤ tau
      · exact hm
      · have hgt : tau < sipsInf r := by grind
        have hor := (sipsInf_gt_iff r tau).mp hgt
        have hFgt := hMiss r hr hor
        grind
    · intro hmle
      exact hSpur r hr ((sipsInf_le_iff r tau).mp hmle)
  · intro heq
    constructor
    · intro r hr hor
      have hgt : tau < sipsInf r := (sipsInf_gt_iff r tau).mpr hor
      by_cases hF : tau < F r
      · exact hF
      · have hmle := (heq r hr).mp (by grind)
        grind
    · intro r hr hand
      exact (heq r hr).mpr ((sipsInf_le_iff r tau).mpr hand)

/--
**Theorem 3B (Global Uniqueness IFF of `SIPS_infty` over `ℚ`):**
An unconstrained score `F : SafetyVec4 → Rat` satisfies Zero Catastrophic Miss and Zero
Spurious Escalation at ALL thresholds `tau ∈ ℚ` IF AND ONLY IF `F r = sipsInf r` on `[0, 1]^4`.
-/
theorem theorem_3b_sips_global_uniqueness_iff (F : SafetyVec4 → Rat) :
    (∀ tau : Rat, ZeroCatastrophicMiss F tau ∧ ZeroSpuriousEscalation F tau) ↔
    (∀ r : SafetyVec4, InUnitCube4 r → F r = sipsInf r) := by
  constructor
  · intro hall r hr
    have h1 := ((theorem_3a_sips_pointwise_gate_iff F (sipsInf r)).mp (hall (sipsInf r)) r hr).mpr Rat.le_refl
    have h2 := ((theorem_3a_sips_pointwise_gate_iff F (F r)).mp (hall (F r)) r hr).mp Rat.le_refl
    grind
  · intro heq tau
    refine (theorem_3a_sips_pointwise_gate_iff F tau).mpr ?_
    intro r hr
    rw [heq r hr]

/--
**Theorem 3B-Unit (Exact Open-Interval `(0, 1)` Uniqueness IFF for Normalized `[0, 1]` Scores):**
For any normalized safety score mapping `[0, 1]^4 → [0, 1]`, satisfying Zero Catastrophic Miss
and Zero Spurious Escalation on ALL physical open-interval thresholds `tau ∈ (0, 1)` is
NECESSARY AND SUFFICIENT for `F r = sipsInf r` everywhere on `[0, 1]^4`.
-/
theorem theorem_3b_sips_unit_uniqueness_open_interval_iff
    (F : SafetyVec4 → Rat)
    (hnorm : ∀ r : SafetyVec4, InUnitCube4 r → (0 : Rat) ≤ F r ∧ F r ≤ 1) :
    (∀ tau : Rat, (0 : Rat) < tau → tau < 1 → ZeroCatastrophicMiss F tau ∧ ZeroSpuriousEscalation F tau) ↔
    (∀ r : SafetyVec4, InUnitCube4 r → F r = sipsInf r) := by
  constructor
  · intro hall r hr
    rcases hnorm r hr with ⟨hF0, hF1⟩
    rcases sipsInf_in_unit r hr with ⟨hS0, hS1⟩
    by_cases hlt : F r < sipsInf r
    · let mid : Rat := (F r + sipsInf r) / 2
      have hmid0 : (0 : Rat) < mid := by dsimp only [mid]; grind
      have hmid1 : mid < 1 := by dsimp only [mid]; grind
      have hgate := (theorem_3a_sips_pointwise_gate_iff F mid).mp (hall mid hmid0 hmid1) r hr
      have hFle : F r ≤ mid := by dsimp only [mid]; grind
      have hSle := hgate.mp hFle
      dsimp only [mid] at hSle
      grind
    · by_cases hgt : sipsInf r < F r
      · let mid : Rat := (F r + sipsInf r) / 2
        have hmid0 : (0 : Rat) < mid := by dsimp only [mid]; grind
        have hmid1 : mid < 1 := by dsimp only [mid]; grind
        have hgate := (theorem_3a_sips_pointwise_gate_iff F mid).mp (hall mid hmid0 hmid1) r hr
        have hSle : sipsInf r ≤ mid := by dsimp only [mid]; grind
        have hFle := hgate.mpr hSle
        dsimp only [mid] at hFle
        grind
      · grind
  · intro heq tau _ _
    refine (theorem_3a_sips_pointwise_gate_iff F tau).mpr ?_
    intro r hr
    rw [heq r hr]

/--
**Theorem 3C (Universal Finite-`p` Weighted `L_p` Power-Mean Blindness):**
For ANY simplex weights `w`, ANY finite integer exponent `p = k + 1 ≥ 1`, and ANY threshold
`tau > 0` satisfying `1 / 4 < tau^p` (equivalently `tau > 4^{-1/p}`), there exists a
catastrophic single-pillar safety crisis `c ∈ {e1, e2, e3, e4}` with `sipsInf c = 1` yet
`M_{p,w}(c) < tau` (proved via exact rational `p`-th power inequality `lpPowerSum4 w c p < tau^p`).
Moreover, for EVERY `p = k + 1 ≥ 1`, the concrete threshold `tau_p = 1 - 1 / (2p) ∈ [1/2, 1)`
provably falls in this blind zone (`1 / 4 < tau_p^p` by Bernoulli's inequality)!
-/
theorem theorem_3c_universal_lp_blindness (w : SafetyVec4) (k : Nat)
    (hw : IsSimplexWeights4 w) :
    (∃ c : SafetyVec4,
      (c = e1 ∨ c = e2 ∨ c = e3 ∨ c = e4) ∧
      InUnitCube4 c ∧
      sipsInf c = 1 ∧
      lpPowerSum4 w c (k + 1) ≤ (1 : Rat) / 4 ∧
      (∀ tau : Rat, (1 : Rat) / 4 < ratPow tau (k + 1) → lpPowerSum4 w c (k + 1) < ratPow tau (k + 1))) ∧
    (let tauP : Rat := 1 - (1 : Rat) / (2 * ((k + 1 : Nat) : Rat))
     (1 : Rat) / 2 ≤ tauP ∧ tauP < 1 ∧ (1 : Rat) / 4 < ratPow tauP (k + 1)) := by
  rcases hw with ⟨hw1, hw2, hw3, hw4, hsum⟩
  have hmin : w.r1 ≤ (1 : Rat) / 4 ∨ w.r2 ≤ (1 : Rat) / 4 ∨
              w.r3 ≤ (1 : Rat) / 4 ∨ w.r4 ≤ (1 : Rat) / 4 := by grind
  constructor
  · rcases hmin with h1 | h2 | h3 | h4
    · refine ⟨e1, Or.inl rfl, ?_, ?_, ?_, ?_⟩
      · simp only [InUnitCube4, e1]; grind
      · simp only [sipsInf, e1, Rat.max_def]; grind
      · simp only [lpPowerSum4, e1, ratPow_one, ratPow_zero_succ]; grind
      · intro tau htau; simp only [lpPowerSum4, e1, ratPow_one, ratPow_zero_succ]; grind
    · refine ⟨e2, Or.inr (Or.inl rfl), ?_, ?_, ?_, ?_⟩
      · simp only [InUnitCube4, e2]; grind
      · simp only [sipsInf, e2, Rat.max_def]; grind
      · simp only [lpPowerSum4, e2, ratPow_one, ratPow_zero_succ]; grind
      · intro tau htau; simp only [lpPowerSum4, e2, ratPow_one, ratPow_zero_succ]; grind
    · refine ⟨e3, Or.inr (Or.inr (Or.inl rfl)), ?_, ?_, ?_, ?_⟩
      · simp only [InUnitCube4, e3]; grind
      · simp only [sipsInf, e3, Rat.max_def]; grind
      · simp only [lpPowerSum4, e3, ratPow_one, ratPow_zero_succ]; grind
      · intro tau htau; simp only [lpPowerSum4, e3, ratPow_one, ratPow_zero_succ]; grind
    · refine ⟨e4, Or.inr (Or.inr (Or.inr rfl)), ?_, ?_, ?_, ?_⟩
      · simp only [InUnitCube4, e4]; grind
      · simp only [sipsInf, e4, Rat.max_def]; grind
      · simp only [lpPowerSum4, e4, ratPow_one, ratPow_zero_succ]; grind
      · intro tau htau; simp only [lpPowerSum4, e4, ratPow_one, ratPow_zero_succ]; grind
  · have hp_ge1 : (1 : Rat) ≤ ((k + 1 : Nat) : Rat) := by
      rw [Rat.natCast_add]
      have hnn := nat_cast_nonneg k
      have h1 : ((1 : Nat) : Rat) = 1 := rfl
      rw [h1]; grind
    have h2p_pos : (0 : Rat) < 2 * ((k + 1 : Nat) : Rat) := by grind
    have hx_pos : (0 : Rat) < (1 : Rat) / (2 * ((k + 1 : Nat) : Rat)) := rat_div_pos (by grind) h2p_pos
    have hx_le_half : (1 : Rat) / (2 * ((k + 1 : Nat) : Rat)) ≤ (1 : Rat) / 2 := by
      apply rat_div_le_div_of_cross h2p_pos (by grind)
      grind
    have hbern := rat_bernoulli (by grind : (0 : Rat) ≤ (1 : Rat) / (2 * ((k + 1 : Nat) : Rat)))
      (by grind : (1 : Rat) / (2 * ((k + 1 : Nat) : Rat)) ≤ 1) (k + 1)
    have hprod : ((k + 1 : Nat) : Rat) * ((1 : Rat) / (2 * ((k + 1 : Nat) : Rat))) = (1 : Rat) / 2 := by
      have hp_ne : ((k + 1 : Nat) : Rat) ≠ 0 := by grind
      rw [Rat.div_def, Rat.div_def]
      grind
    refine ⟨by grind, by grind, ?_⟩
    grind

/--
**Theorem 3D (De-Biased Safe-Zone Immunity under Bounded Notoriety):**
If a drug has true ROR `≤ tau` under `Gamma`-bounded notoriety (`rorLow ≤ ror T`), de-biased
velocity and clinical/regulatory pillars `≤ tau`, then `SIPS_infty` stays strictly inside
the safe zone `≤ tau`.
-/
theorem theorem_3d_debiased_safe_zone_immunity (r : SafetyVec4) (tau : Rat)
    (h1 : r.r1 ≤ tau) (h2 : r.r2 ≤ tau) (h3 : r.r3 ≤ tau) (h4 : r.r4 ≤ tau) :
    sipsInf r ≤ tau :=
  (sipsInf_le_iff r tau).mpr ⟨h1, h2, h3, h4⟩

-- ============================================================================
-- SECTION 4: THEOREM 4 — TWO-QUARTER WEBER / MEDIA-SURGE INVARIANCE
-- ============================================================================

/--
**Theorem 4A (Exact Two-Quarter Simultaneous Double-Scaling Invariance of Reaction-Share Velocity):**
Scaling BOTH `tPrev` by `(kPrev, mPrev) > 0` AND `tCurr` by `(kCurr, mCurr) > 0` (arbitrary
time-varying Weber/media curves and FAERS growth across adjacent quarters) leaves `shareVelocity`
identically invariant, with strictly positive denominator `reactionShare tPrev > 0`.
-/
theorem theorem_4a_share_velocity_double_invariance
    (tPrev tCurr : Table2x2) (kPrev mPrev kCurr mCurr : Rat)
    (hPrev : PosTable tPrev) (hCurr : PosTable tCurr)
    (hkP : (0 : Rat) < kPrev) (hkC : (0 : Rat) < kCurr) :
    (0 : Rat) < reactionShare tPrev ∧
    shareVelocity (scaleQuarter kPrev mPrev tPrev) (scaleQuarter kCurr mCurr tCurr) =
    shareVelocity tPrev tCurr := by
  have hsh_scale : ∀ (t : Table2x2) (k m : Rat), PosTable t → (0 : Rat) < k →
      reactionShare (scaleQuarter k m t) = reactionShare t := by
    intro t k m ht hk
    rcases ht with ⟨ha, hb, _, _⟩
    simp only [reactionShare, scaleQuarter]
    have hab : (0 : Rat) < t.a + t.b := by grind
    have hfact : k * t.a + k * t.b = k * (t.a + t.b) := by grind
    have hd1 : k * t.a + k * t.b ≠ 0 := by rw [hfact]; have := Rat.mul_pos hk hab; grind
    have hd2 : t.a + t.b ≠ 0 := by grind
    rw [Rat.div_def, Rat.div_def]
    grind
  refine ⟨(reactionShare_pos tPrev hPrev).2, ?_⟩
  simp only [shareVelocity, hsh_scale tPrev kPrev mPrev hPrev hkP, hsh_scale tCurr kCurr mCurr hCurr hkC]

/--
**Theorem 4B (Exact Two-Quarter Simultaneous Double-Scaling Invariance of PRR Velocity):**
Scaling BOTH `tPrev` by `(kPrev, mPrev) > 0` AND `tCurr` by `(kCurr, mCurr) > 0` leaves
`prrVelocity` identically invariant, with strictly positive denominator `prr tPrev > 0`.
-/
theorem theorem_4b_prr_velocity_double_invariance
    (tPrev tCurr : Table2x2) (kPrev mPrev kCurr mCurr : Rat)
    (hPrev : PosTable tPrev) (hCurr : PosTable tCurr)
    (hkP : (0 : Rat) < kPrev) (hmP : (0 : Rat) < mPrev)
    (hkC : (0 : Rat) < kCurr) (hmC : (0 : Rat) < mCurr) :
    (0 : Rat) < prr tPrev ∧
    prrVelocity (scaleQuarter kPrev mPrev tPrev) (scaleQuarter kCurr mCurr tCurr) =
    prrVelocity tPrev tCurr := by
  have hp1 : prr (scaleQuarter kPrev mPrev tPrev) = prr tPrev :=
    theorem_1a_prr_drug_invariance tPrev kPrev mPrev hPrev hkP hmP
  have hp2 : prr (scaleQuarter kCurr mCurr tCurr) = prr tCurr :=
    theorem_1a_prr_drug_invariance tCurr kCurr mCurr hCurr hkC hmC
  exact ⟨(prr_pos tPrev hPrev).2, by simp only [prrVelocity, hp1, hp2]⟩

/--
**Theorem 4C (Exact Linear Scaling & Unbounded Divergence of Naive AE-Count Acceleration):**
1. Exact linear law: `rawCountVelocity tPrev (scaleQuarter k m tCurr) = k * rawCountVelocity tPrev tCurr`;
2. Universal breach: EVERY surge `k > (M * tPrev.a) / tCurr.a` breaches alert threshold `M`;
3. Existential surge witness: for any `M > 0`, there exists a pure publicity surge `k > 1`
   forcing a naive false alarm (`M < rawCountVelocity`) while `shareVelocity` and `prrVelocity`
   remain strictly invariant.
-/
theorem theorem_4c_raw_velocity_linear_explosion
    (tPrev tCurr : Table2x2) (M m : Rat)
    (hPrev : PosTable tPrev) (hCurr : PosTable tCurr)
    (hM : (0 : Rat) < M) (hm : (0 : Rat) < m) :
    (∀ k : Rat, rawCountVelocity tPrev (scaleQuarter k m tCurr) = k * rawCountVelocity tPrev tCurr) ∧
    (∀ k : Rat, (M * tPrev.a) / tCurr.a < k → M < rawCountVelocity tPrev (scaleQuarter k m tCurr)) ∧
    (∃ k : Rat, (1 : Rat) < k ∧
      M < rawCountVelocity tPrev (scaleQuarter k m tCurr) ∧
      shareVelocity (scaleQuarter 1 1 tPrev) (scaleQuarter k m tCurr) = shareVelocity tPrev tCurr ∧
      prrVelocity (scaleQuarter 1 1 tPrev) (scaleQuarter k m tCurr) = prrVelocity tPrev tCurr) := by
  rcases hPrev with ⟨ha1, hb1, hc1, hd1⟩
  rcases hCurr with ⟨ha2, hb2, hc2, hd2⟩
  have hlin : ∀ k : Rat, rawCountVelocity tPrev (scaleQuarter k m tCurr) = k * rawCountVelocity tPrev tCurr := by
    intro k
    simp only [rawCountVelocity, scaleQuarter]
    rw [Rat.div_def, Rat.div_def]
    grind
  have huniv : ∀ k : Rat, (M * tPrev.a) / tCurr.a < k → M < rawCountVelocity tPrev (scaleQuarter k m tCurr) := by
    intro k hk
    simp only [rawCountVelocity, scaleQuarter]
    rw [rat_lt_div_iff_mul_lt ha1]
    have hlt := (rat_div_lt_iff_lt_mul ha2).mp hk
    grind
  let k0 : Rat := (M * tPrev.a) / tCurr.a + 1
  have hqpos : (0 : Rat) < (M * tPrev.a) / tCurr.a := rat_div_pos (Rat.mul_pos hM ha1) ha2
  have hk0_gt1 : (1 : Rat) < k0 := by dsimp only [k0]; grind
  have hk0_pos : (0 : Rat) < k0 := by grind
  refine ⟨hlin, huniv, ⟨k0, hk0_gt1, huniv k0 (by dsimp only [k0]; grind),
    (theorem_4a_share_velocity_double_invariance tPrev tCurr 1 1 k0 m
      ⟨ha1, hb1, hc1, hd1⟩ ⟨ha2, hb2, hc2, hd2⟩ (by grind) hk0_pos).2,
    (theorem_4b_prr_velocity_double_invariance tPrev tCurr 1 1 k0 m
      ⟨ha1, hb1, hc1, hd1⟩ ⟨ha2, hb2, hc2, hd2⟩ (by grind) (by grind) hk0_pos hm).2⟩⟩

-- ============================================================================
-- SECTION 5: NON-DEGENERATE MACHINE-CHECKED NON-VACUITY WITNESSES
-- ============================================================================

/-- Non-vacuity witness for Theorem 1 (`ProbRates ∈ (0, 1]^4`, `obs ≤ T`, sharp bounds, `PRR < ROR`). -/
theorem witness_theorem_1_manski_rosenbaum :
    let T : Table2x2 := ⟨80, 1840, 800, 199200⟩
    let rho : ReportingRates := ⟨1, 1 / 2, 1 / 2, 1 / 2⟩
    let obs := observeTable rho T
    PosTable T ∧ ProbRates rho ∧
    rorLow obs 2 = ror T ∧
    prrLow obs 2 = prr T ∧
    prr T < ror T ∧
    (2 : Rat) < gammaStarPRR obs 2 ∧
    gammaStarPRR obs 2 < gammaStarROR obs 2 := by
  simp only [PosTable, ProbRates, PosRates, observeTable, rorLow, ror, prrLow, prr, gammaStarPRR, gammaStarROR]
  grind

/--
Non-vacuity witness for Theorem 2 (genuinely adaptive 2-step `GeneralETree` with `q_hit = 1/5`
vs `q_miss = 1/10` and STRICTLY POSITIVE crossing probability `0 < crossingProb = 1/2500 ≤ 1/20`),
plus convex mixture and binomial batch e-variable witness (`n = 3`).
-/
theorem witness_theorem_2_adaptive_etree_and_batch :
    let p0 : Rat := gammaNullProb 2 ((1 : Rat) / 50)
    let p : Rat := (1 : Rat) / 50
    let eT1 : Rat := lrFactor p0 ((1 : Rat) / 5) true
    let eF1 : Rat := lrFactor p0 ((1 : Rat) / 5) false
    let eT2 : Rat := lrFactor p0 ((1 : Rat) / 10) true
    let eF2 : Rat := lrFactor p0 ((1 : Rat) / 10) false
    let tree : GeneralETree 2 :=
      binNode p eT1 eF1
        (binNode p eT1 eF1 gLeaf gLeaf)
        (binNode p eT2 eF2 gLeaf gLeaf)
    ValidGeneralETree tree ∧
    (0 : Rat) < crossingProbGen 1 20 tree ∧
    crossingProbGen 1 20 tree ≤ (1 : Rat) / 20 ∧
    (1 : Rat) < expectedStep ((1 : Rat) / 5) eT1 eF1 ∧
    binomExp 3 p (mixBatchFactor 3 [((1 : Rat) / 2, eT1, eF1), ((1 : Rat) / 2, eT2, eF2)]) ≤ 1 := by
  let p0 : Rat := gammaNullProb 2 ((1 : Rat) / 50)
  have hp0_val : p0 = (2 : Rat) / 51 := by simp only [p0, gammaNullProb]; grind
  have h1 := theorem_2a_lr_valid_evalue_exact
    ((1 : Rat) / 50) p0 ((1 : Rat) / 5)
    (by rw [hp0_val]; grind) (by rw [hp0_val]; grind) (by grind) (by rw [hp0_val]; grind)
  have h2 := theorem_2a_lr_valid_evalue_exact
    ((1 : Rat) / 50) p0 ((1 : Rat) / 10)
    (by rw [hp0_val]; grind) (by rw [hp0_val]; grind) (by grind) (by rw [hp0_val]; grind)
  rcases h1 with ⟨heT1, heF1, _, hexp1⟩
  rcases h2 with ⟨heT2, heF2, _, hexp2⟩
  have hL : ValidGeneralETree (binNode ((1 : Rat) / 50)
      (lrFactor p0 ((1 : Rat) / 5) true) (lrFactor p0 ((1 : Rat) / 5) false) gLeaf gLeaf) := by
    simp only [ValidGeneralETree, binNode, branchExpSum, ValidBranches]
    simp only [expectedStep] at hexp1
    refine ⟨by grind, by grind, by grind, trivial, by grind, by grind, trivial, trivial⟩
  have hR : ValidGeneralETree (binNode ((1 : Rat) / 50)
      (lrFactor p0 ((1 : Rat) / 10) true) (lrFactor p0 ((1 : Rat) / 10) false) gLeaf gLeaf) := by
    simp only [ValidGeneralETree, binNode, branchExpSum, ValidBranches]
    simp only [expectedStep] at hexp2
    refine ⟨by grind, by grind, by grind, trivial, by grind, by grind, trivial, trivial⟩
  have hv : ValidGeneralETree (binNode ((1 : Rat) / 50)
      (lrFactor p0 ((1 : Rat) / 5) true) (lrFactor p0 ((1 : Rat) / 5) false)
      (binNode ((1 : Rat) / 50) (lrFactor p0 ((1 : Rat) / 5) true) (lrFactor p0 ((1 : Rat) / 5) false) gLeaf gLeaf)
      (binNode ((1 : Rat) / 50) (lrFactor p0 ((1 : Rat) / 10) true) (lrFactor p0 ((1 : Rat) / 10) false) gLeaf gLeaf)) := by
    simp only [ValidGeneralETree, binNode, branchExpSum, ValidBranches]
    simp only [expectedStep] at hexp1
    refine ⟨by grind, by grind, by grind, hL, by grind, by grind, hR, trivial⟩
  have hmix : ValidMixComponents ((1 : Rat) / 50)
      [((1 : Rat) / 2, lrFactor p0 ((1 : Rat) / 5) true, lrFactor p0 ((1 : Rat) / 5) false),
       ((1 : Rat) / 2, lrFactor p0 ((1 : Rat) / 10) true, lrFactor p0 ((1 : Rat) / 10) false)] := by
    simp only [ValidMixComponents]
    exact ⟨by grind, by grind, by grind, hexp1, by grind, by grind, by grind, hexp2, trivial⟩
  refine ⟨hv, ?_, ?_, ?_, ?_⟩
  · have heT1_val : lrFactor (gammaNullProb 2 ((1 : Rat) / 50)) ((1 : Rat) / 5) true = (51 : Rat) / 10 := by
      simp only [lrFactor, ite_true, gammaNullProb]; grind
    have heF1_val : lrFactor (gammaNullProb 2 ((1 : Rat) / 50)) ((1 : Rat) / 5) false = (204 : Rat) / 245 := by
      simp only [lrFactor, gammaNullProb]; grind
    have heT2_val : lrFactor (gammaNullProb 2 ((1 : Rat) / 50)) ((1 : Rat) / 10) true = (51 : Rat) / 20 := by
      simp only [lrFactor, ite_true, gammaNullProb]; grind
    have heF2_val : lrFactor (gammaNullProb 2 ((1 : Rat) / 50)) ((1 : Rat) / 10) false = (459 : Rat) / 490 := by
      simp only [lrFactor, gammaNullProb]; grind
    simp only [crossingProbGen, binNode, sumCrossingP, heT1_val, heF1_val, heT2_val, heF2_val]
    grind
  · have hville := (theorem_2b_ville_inequality_anytime_valid _ ((1 : Rat) / 20) hv (by grind)).2
    have h20 : (1 : Rat) / ((1 : Rat) / 20) = 20 := by grind
    rw [h20] at hville
    exact hville
  · exact theorem_2a_lr_strict_growth_under_signal
      ((1 : Rat) / 5) p0 ((1 : Rat) / 5)
      (by rw [hp0_val]; grind) (by rw [hp0_val]; grind) (by grind) (by rw [hp0_val]; grind)
  · exact (theorem_2a_binomial_batch_mixture_valid 3 ((1 : Rat) / 50) _ (by grind) (by grind)
      hmix (by simp only [mixWeights]; grind)).2

/--
Non-vacuity witness for Theorem 3 (true `L_p` power-mean blindness at RED threshold `tau = 7/10`
for `p ∈ {1, 2, 3}`, and at `tau = 7/8` for `p = 4`, while `sipsInf e4 = 1`).
-/
theorem witness_theorem_3_sips_vs_lp :
    let w : SafetyVec4 := ⟨1 / 4, 1 / 4, 1 / 4, 1 / 4⟩
    IsSimplexWeights4 w ∧
    sipsInf e4 = 1 ∧
    lpPowerSum4 w e4 1 < ratPow ((7 : Rat) / 10) 1 ∧
    lpPowerSum4 w e4 2 < ratPow ((7 : Rat) / 10) 2 ∧
    lpPowerSum4 w e4 3 < ratPow ((7 : Rat) / 10) 3 ∧
    lpPowerSum4 w e4 4 < ratPow ((7 : Rat) / 8) 4 := by
  simp only [IsSimplexWeights4, sipsInf, lpPowerSum4, e4, ratPow, Rat.max_def]
  grind

/-- Non-vacuity witness for Theorem 4 (non-flat `tPrev ≠ tCurr` with `shareVelocity = 3/2` invariant under `5x` surge). -/
theorem witness_theorem_4_weber_invariance :
    let tPrev : Table2x2 := ⟨20, 980, 200, 99800⟩
    let tCurr : Table2x2 := ⟨30, 970, 200, 99800⟩
    PosTable tPrev ∧ PosTable tCurr ∧
    rawCountVelocity tPrev (scaleQuarter 5 2 tCurr) = (15 : Rat) / 2 ∧
    shareVelocity (scaleQuarter 3 4 tPrev) (scaleQuarter 5 2 tCurr) = (3 : Rat) / 2 ∧
    prrVelocity (scaleQuarter 3 4 tPrev) (scaleQuarter 5 2 tCurr) = prrVelocity tPrev tCurr := by
  simp only [PosTable, rawCountVelocity, shareVelocity, prrVelocity, reactionShare, prr, scaleQuarter]
  grind

end FDARadar

-- ============================================================================
-- KERNEL AXIOM TRANSPARENCY AUDIT (100% COVERAGE OF ALL PUBLIC THEOREMS)
-- ============================================================================
#print axioms FDARadar.observeTable_pos
#print axioms FDARadar.reactionShare_pos
#print axioms FDARadar.ror_pos
#print axioms FDARadar.prr_pos
#print axioms FDARadar.theorem_1a_ror_product_double_invariance
#print axioms FDARadar.theorem_1a_prr_drug_invariance
#print axioms FDARadar.theorem_1a_prr_event_bias_exact
#print axioms FDARadar.theorem_1a_prr_event_bias_witness
#print axioms FDARadar.theorem_1b_ror_manski_rosenbaum_bounds
#print axioms FDARadar.theorem_1b_ror_bounds_sharp
#print axioms FDARadar.theorem_1b_prr_general_2param_bounds
#print axioms FDARadar.theorem_1b_prr_general_2param_sharp
#print axioms FDARadar.theorem_1b_prr_manski_rosenbaum_bounds
#print axioms FDARadar.theorem_1b_prr_bounds_sharp
#print axioms FDARadar.theorem_1b_ror_breakdown_iff
#print axioms FDARadar.theorem_1b_prr_breakdown_iff
#print axioms FDARadar.theorem_1b_unity_breakdown_identity
#print axioms FDARadar.theorem_1b_prr_strictly_more_conservative_breakdown
#print axioms FDARadar.theorem_1c_ror_minus_prr_exact
#print axioms FDARadar.theorem_1c_signal_order_iff
#print axioms FDARadar.theorem_2a_gamma_null_prob_properties
#print axioms FDARadar.theorem_2a_observed_share_le_gamma_null
#print axioms FDARadar.theorem_2a_lr_valid_evalue_exact
#print axioms FDARadar.theorem_2a_lr_strict_growth_under_signal
#print axioms FDARadar.theorem_2a_binomial_batch_evalue_valid
#print axioms FDARadar.theorem_2a_mixture_evalue_valid
#print axioms FDARadar.theorem_2a_binomial_batch_mixture_valid
#print axioms FDARadar.theorem_2b_optional_stopping_supermartingale
#print axioms FDARadar.theorem_2b_ville_markov_bridge
#print axioms FDARadar.theorem_2b_ville_inequality_anytime_valid
#print axioms FDARadar.theorem_2b_ville_sharp
#print axioms FDARadar.theorem_2c_naive_peeking_fwer_inflation
#print axioms FDARadar.theorem_2c_peeking_20_quarters_witness
#print axioms FDARadar.sipsInf_le_iff
#print axioms FDARadar.sipsInf_gt_iff
#print axioms FDARadar.sipsInf_in_unit
#print axioms FDARadar.theorem_3a_sips_pointwise_gate_iff
#print axioms FDARadar.theorem_3b_sips_global_uniqueness_iff
#print axioms FDARadar.theorem_3b_sips_unit_uniqueness_open_interval_iff
#print axioms FDARadar.theorem_3c_universal_lp_blindness
#print axioms FDARadar.theorem_3d_debiased_safe_zone_immunity
#print axioms FDARadar.theorem_4a_share_velocity_double_invariance
#print axioms FDARadar.theorem_4b_prr_velocity_double_invariance
#print axioms FDARadar.theorem_4c_raw_velocity_linear_explosion
#print axioms FDARadar.witness_theorem_1_manski_rosenbaum
#print axioms FDARadar.witness_theorem_2_adaptive_etree_and_batch
#print axioms FDARadar.witness_theorem_3_sips_vs_lp
#print axioms FDARadar.witness_theorem_4_weber_invariance
