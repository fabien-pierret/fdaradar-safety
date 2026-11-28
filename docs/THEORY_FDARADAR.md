# FDARadar — Mathematical Specification (Strict 3-Layer Epistemic Architecture)

**Author:** Fabien Pierret (`ORCID: 0009-0001-1223-2170`)  
**Companion Lean 4 Core:** `lean/FDARadarCore.lean` (**`48` public theorems**, **`0 sorry`**, standard Lean axioms ONLY, independently audited by 2 agents)

---

## Strict 3-Layer Epistemic Separation

Every result in `FDARadar` is strictly assigned to one of three verification layers:

1. **Layer 1 — Machine-Checked Deterministic Algebraic & Finite-Tree Core (`lean/FDARadarCore.lean`, Lean 4.36.0, `0 sorry`):** Exact ordered-field identities over $\mathbb{Q}$ (transferring verbatim to $\mathbb{R}$) and exact finite-horizon probability-tree theorems verified using standard kernel axioms ONLY (`propext`, `Classical.choice`, `Quot.sound`), zero external dependencies, all denominators strictly positive, genuine reporting probabilities $\rho \in (0, 1]^4$ (`ProbRates`) for all sharpness witnesses, and verified by an independent Lean kernel `Lean.collectAxioms` sweep.
2. **Layer 2 — Analytical Statistical & Asymptotic Theory (`paper_latex/main.tex`):** Infinite-horizon monotone-convergence extension ($T \to \infty$) of Ville's inequality, log-optimal (GROW) Kelly betting rates, Wilson/Clopper–Pearson upper confidence bounds for empirical background rate $\hat{r}_{0,t}$, correlated-peeking comparison (Armitage–McPherson–Rowe vs. independent quarters), and READUS-PV active-comparator causal interpretation.
3. **Layer 3 — Reproducible Empirical Validation (`sim/run_openfda_benchmark.py`):** Live retrospective evaluation on official openFDA FAERS (`drug/event`), FDA Enforcement (`drug/enforcement`), FDA SPL Labeling (`drug/label`), ClinicalTrials.gov API v2, and ChEMBL drug safety warnings across historical FDA safety catalysts and matched therapeutic-class negative controls.

---

## Theorem 1 — Exact 2×2 Contingency Disproportionality & Manski–Rosenbaum Sensitivity Envelopes

Let a true underlying adverse-event $2 \times 2$ population table have strictly positive counts $(A, B, C, D) \in \mathbb{Q}_{>0}^4$ ($A$: drug+event, $B$: drug+other events, $C$: comparator drugs+event, $D$: comparator drugs+other events). Spontaneous reporting observes $(a, b, c, d) = (\rho_a A, \rho_b B, \rho_c C, \rho_d D)$ with cell reporting multipliers $\rho_a, \rho_b, \rho_c, \rho_d > 0$ (and genuine reporting probabilities $\rho_k \in (0, 1]$ enforcing true underreporting $\text{obs} \le T$). Define:
$$\mathrm{ROR}(a, b, c, d) = \frac{ad}{bc}, \qquad \mathrm{PRR}(a, b, c, d) = \frac{a(c+d)}{c(a+b)}.$$

### Layer 1 Machine-Checked Theorems (`FDARadarCore.lean`)
- **Theorem 1A (Exact Reporting-Invariance Dichotomy):**
  1. *ROR Product-Form Double Invariance:* For ALL positive multipliers $\alpha_D, \alpha_{\bar{D}}, \beta_E, \beta_{\bar{E}} > 0$ with $\rho = (\alpha_D \beta_E, \alpha_D \beta_{\bar{E}}, \alpha_{\bar{D}} \beta_E, \alpha_{\bar{D}} \beta_{\bar{E}})$, $\mathrm{ROR}_{\mathrm{obs}} = \mathrm{ROR}_{\mathrm{true}}$ identically.
  2. *PRR Drug-Level Invariance:* When $\beta_E = \beta_{\bar{E}}$ ($\rho_a = \rho_b = \alpha_D$, $\rho_c = \rho_d = \alpha_{\bar{D}}$), $\mathrm{PRR}_{\mathrm{obs}} = \mathrm{PRR}_{\mathrm{true}}$ identically.
  3. *Universal PRR Event-Bias Distortion Identity (`theorem_1a_prr_event_bias_exact`):* Under arbitrary product-form reporting,
     $$\mathrm{PRR}_{\mathrm{obs}} - \mathrm{PRR}_{\mathrm{true}} = \frac{A(\beta_E - \beta_{\bar{E}})(BC - AD)}{C(\beta_E A + \beta_{\bar{E}} B)(A + B)},$$
     so $\mathrm{PRR}_{\mathrm{obs}} \ne \mathrm{PRR}_{\mathrm{true}} \iff (\beta_E \ne \beta_{\bar{E}} \land AD \ne BC)$ (with a concrete `ProbRates ∈ (0, 1]^4` witness).
- **Theorem 1B (Sharp Manski–Rosenbaum Envelopes — Attained under Valid `ProbRates ∈ (0, 1]^4`):**
  1. *Sharp ROR Interval ($\Gamma \ge 1$):* Under $\Gamma^{-1} \le \frac{\rho_a \rho_d}{\rho_b \rho_c} \le \Gamma$,
     $$\mathrm{ROR}_{\mathrm{low}}(\Gamma) := \frac{\mathrm{ROR}_{\mathrm{obs}}}{\Gamma} \le \mathrm{ROR}_{\mathrm{true}} \le \Gamma \cdot \mathrm{ROR}_{\mathrm{obs}} =: \mathrm{ROR}_{\mathrm{high}}(\Gamma),$$
     with both endpoints tightly attained by valid reporting probabilities $\rho \in (0, 1]^4$ (`T ≥ obs`).
  2. *General 2-Parameter PRR Interval ($\Gamma_1, \Gamma_0 \ge 1$, NO background-parity assumption):* Under $\Gamma_1^{-1} \le \rho_a/\rho_b \le \Gamma_1$ and $\Gamma_0^{-1} \le \rho_c/\rho_d \le \Gamma_0$,
     $$\mathrm{PRR}_{\mathrm{low}}(\Gamma_1, \Gamma_0) := \frac{a(\Gamma_0 c + d)}{\Gamma_0 c(a + \Gamma_1 b)} \le \mathrm{PRR}_{\mathrm{true}} \le \frac{\Gamma_1 a(c + \Gamma_0 d)}{c(\Gamma_1 a + b)} =: \mathrm{PRR}_{\mathrm{high}}(\Gamma_1, \Gamma_0),$$
     tightly attained under `ProbRates ∈ (0, 1]^4`. Setting $\Gamma_0 = 1$ ($\rho_c = \rho_d$, background parity) specializes to $\mathrm{PRR}_{\mathrm{low}}(\Gamma) = \frac{a(c+d)}{c(a+\Gamma b)}$ and $\mathrm{PRR}_{\mathrm{high}}(\Gamma) = \frac{\Gamma a(c+d)}{c(\Gamma a + b)}$.
  3. *Exact Breakdown-Point IFFs & Conservatism Gap (under background parity $\rho_c = \rho_d$):*
     For any $\tau > 0$ and $\Gamma > 0$:
     $$\mathrm{ROR}_{\mathrm{low}}(\Gamma) > \tau \iff \Gamma < \Gamma^*_{\mathrm{ROR}}(\tau) := \frac{ad}{\tau bc}, \qquad \mathrm{PRR}_{\mathrm{low}}(\Gamma) > \tau \iff \Gamma < \Gamma^*_{\mathrm{PRR}}(\tau) := \frac{a(c + d - \tau c)}{\tau bc}.$$
     Note $\Gamma^*_{\mathrm{PRR}}(\tau) > 0 \iff \tau < (c+d)/c$ and $\Gamma^*_{\mathrm{PRR}}(\tau) > 1 \iff \mathrm{PRR}_{\mathrm{obs}} > \tau$. On every positive table, $\Gamma^*_{\mathrm{PRR}}(1) = \mathrm{ROR}_{\mathrm{obs}}$ identically, and for every $\tau > 1$:
     $$\Gamma^*_{\mathrm{ROR}}(\tau) - \Gamma^*_{\mathrm{PRR}}(\tau) = \frac{a(\tau - 1)}{\tau b} > 0.$$
- **Theorem 1C (Exact PRR–ROR Algebraic Ordering):** For all $a,b,c,d > 0$,
  $$\mathrm{ROR} - \mathrm{PRR} = \frac{a(ad - bc)}{bc(a+b)},$$
  so $\mathrm{ROR} > 1 \iff \mathrm{PRR} > 1 \iff ad > bc$, and on every positive signal ($ad > bc$), $\mathrm{PRR} < \mathrm{ROR}$ strictly.

---

## Theorem 2 — $\Gamma$-Robust Anytime-Valid Sequential E-Process, Binomial Batches & Exact Ville Control

### Layer 1 Machine-Checked Theorems (`FDARadarCore.lean`)
Let $r_{0,t} \in (0, 1)$ denote a known/predictable upper bound on the background adverse-event reporting rate at step $t$ (see Layer 2 below for finite-sample estimation of $r_{0,t}$ from FAERS). Define the $\Gamma$-inflated composite null cap:
$$p_0(\Gamma; r_0) := \frac{\Gamma r_0}{1 - r_0 + \Gamma r_0}, \qquad L(x; p_0, q) := \begin{cases} q / p_0 & (x = 1), \\ (1 - q)/(1 - p_0) & (x = 0). \end{cases}$$

- **Theorem 2A ($\Gamma$-Null Odds Cap, Causal Bridge, Single-Step & Quarterly Binomial-Batch E-Variables):**
  1. *Exact Odds Scaling (`theorem_2a_gamma_null_prob_properties`):* For $r_0 \in (0, 1)$ and $1 \le \Gamma_1 < \Gamma_2$, denominators are strictly positive, $r_0 \le p_0(\Gamma_1; r_0) < 1$, $p_0(\Gamma_1; r_0) < p_0(\Gamma_2; r_0)$, and $\frac{p_0(\Gamma_1; r_0)}{1 - p_0(\Gamma_1; r_0)} = \Gamma_1 \frac{r_0}{1 - r_0}$.
  2. *Causal Section 1 $\to$ Section 2 Bridge (`theorem_2a_observed_share_le_gamma_null`):* If true drug reaction share satisfies $A/(A+B) \le r_0 < 1$ and differential notoriety satisfies $\rho_a / \rho_b \le \Gamma$, then observed share $a/(a+b) \le p_0(\Gamma; r_0)$.
  3. *Single-Step Supermartingale & Arithmetic Growth:* For $0 < p_0 < q < 1$ and $p \le p_0$, $\mathbb{E}_p[L] = 1 - \frac{(p_0 - p)(q - p_0)}{p_0(1 - p_0)} \le 1$; conversely for $p > p_0$, $\mathbb{E}_p[L] > 1$.
  4. *Quarterly Binomial-Batch & Batch-Mixture Validity (`theorem_2a_binomial_batch_evalue_valid`, `theorem_2a_binomial_batch_mixture_valid`):* For ANY batch size $n \in \mathbb{N}$ (quarterly FAERS drug count $n_t = a_t + b_t$) and ANY convex mixture over predictable alternatives $\{q^{(j)}\}_{j=1}^m$ with $\sum w_j = 1, w_j \ge 0$, the exact quarterly batch e-factor
     $$E_t(a_t) = \sum_{j=1}^m w_j \left(\frac{q^{(j)}}{p_{0,t}(\Gamma)}\right)^{a_t} \left(\frac{1 - q^{(j)}}{1 - p_{0,t}(\Gamma)}\right)^{n_t - a_t}$$
     has exact $\mathrm{Binomial}(n_t, p)$ expectation $\sum_j w_j (\mathbb{E}_p[L_j])^{n_t} \le 1$ whenever $p \le p_{0,t}(\Gamma)$.
- **Theorem 2B (General Finite-Branching Optional Stopping & Exact Ville's Maximal Inequality):**
  Over ANY finite-branching adaptive e-process tree `GeneralETree T` of arbitrary horizon $T \in \mathbb{N}$ (covering both single-case streams and quarterly `Binomial(n_t, p_t)` batches) with barrier $\theta = 1/\alpha$ ($\alpha > 0$) and first-hitting time $\tau = \inf\{t \le T : M_t \ge \theta\}$:
  $$0 \le \mathbb{E}[M_{T \wedge \tau}] \le 1 \quad \text{and} \quad 0 \le \mathbb{P}\!\left(\exists t \le T,\; M_t \ge \frac{1}{\alpha}\right) \le \alpha,$$
  uniformly across every finite horizon $T \in \mathbb{N}$, with **exact sharpness** (`= alpha`) proved for every $\alpha \in (0, 1]$ (`theorem_2b_ville_sharp`).
- **Theorem 2C (Naive Independent-Quarter Peeking Inflation):** Under repeated independent fixed-horizon null looks at level $\alpha \in (0, 1)$, $F(T) = 1 - (1-\alpha)^T$ is strictly increasing in $T$ and exceeds $\alpha$ for all $T \ge 2$ (witness: $F(20) > 0.64$ at $\alpha = 0.05$).

### Layer 2 Analytical Extensions
- **Infinite-Horizon Extension ($T \to \infty$):** By monotone continuity of probability measures on nested crossing events $A_T = \{\exists t \le T, M_t \ge 1/\alpha\} \uparrow A_\infty$, $\mathbb{P}(\exists t \in \mathbb{N}, M_t \ge 1/\alpha) = \lim_{T \to \infty} \mathbb{P}(A_T) \le \alpha$.
- **Empirical Background Rate $\hat{r}_{0,t}$:** In FAERS deployment (Layer 3), $r_{0,t}$ is estimated predictably from prior/background comparator counts $c_t / (c_t + d_t)$ safeguarded by a one-sided Wilson upper confidence bound (using $\mathcal{F}_{t-1}$ or large-$N$ comparator pool where $c_t + d_t \sim 10^5\text{--}10^6$).
- **Correlated Cumulative Peeking:** Theorem 2C's $1 - (1-\alpha)^T$ models independent quarterly screening and serves as an upper reference relative to positively correlated cumulative looks (which still inflate FWER to ~25–30% over 20 looks at $\alpha=5\%$, Armitage–McPherson–Rowe 1969).

---

## Theorem 3 — 4-Pillar Minimax Safety Veto `SIPS∞` & Universal $L_p$ Power-Mean Blindness

### Layer 2/3 Operational Specification
Each audited drug–event profile yields four normalized risk pillars $r = (r_1, r_2, r_3, r_4) \in [0, 1]^4$:
1. **$r_1$ (Disproportionality & Anytime-Valid E-Process):** Normalized evidence from $\log M_t / \log(1/\alpha)$ and $\mathrm{ROR}_{\mathrm{low}}(\Gamma)$ / $\mathrm{PRR}_{\mathrm{low}}(\Gamma)$.
2. **$r_2$ (Notoriety-Corrected Quarterly Acceleration):** Excess reaction-share velocity relative to rolling baseline (immune to uniform brand-wide Weber/media surges).
3. **$r_3$ (Clinical Severity Escalation):** Excess death, life-threatening, or hospitalization share in FAERS reports relative to background.
4. **$r_4$ (Regulatory & ClinicalTrials Concordance):** Verified Class I/II FDA enforcement recalls (`drug/enforcement`), Boxed Warnings (`drug/label`), and safety-terminated ClinicalTrials.gov studies.

The **`SIPS∞` Safety Score** is $\mathrm{SIPS}_\infty(r) := \|r\|_\infty = \max(r_1, r_2, r_3, r_4) \in [0, 1]$ (displayed on `0–100`), with gap-free traffic-light regimes aligned with the Lean closed-safe (`≤ tau`) / strict-alert (`> tau`) convention:
- **GREEN (Safe):** $[0, 40]$ (`sipsInf r ≤ 0.40`)
- **ORANGE (Watch / Elevated):** $(40, 70]$ (`0.40 < sipsInf r ≤ 0.70`)
- **RED (Critical Safety Signal):** $(70, 100]$ (`sipsInf r > 0.70`)

### Layer 1 Machine-Checked Theorems (`FDARadarCore.lean`)
- **Theorem 3A (Pointwise Gate Equivalence IFF):** A score $F : \mathrm{SafetyVec4} \to \mathbb{Q}$ satisfies Zero Catastrophic Miss ($\exists k, r_k > \tau \implies F(r) > \tau$) and Zero Spurious Escalation ($\forall k, r_k \le \tau \implies F(r) \le \tau$) at threshold $\tau$ **iff** $(F(r) \le \tau \iff \|r\|_\infty \le \tau)$ on $[0, 1]^4$.
- **Theorem 3B (Global Uniqueness IFF — Unconstrained & Normalized Open-Interval):**
  1. Over unconstrained $F : [0,1]^4 \to \mathbb{Q}$, both axioms hold for ALL $\tau \in \mathbb{Q}$ **iff** $F(r) = \|r\|_\infty$ everywhere on $[0, 1]^4$ (`theorem_3b_sips_global_uniqueness_iff`).
  2. Over normalized scores $F : [0,1]^4 \to [0,1]$, both axioms hold for ALL physical open-interval thresholds $\tau \in (0, 1)$ **iff** $F(r) = \|r\|_\infty$ everywhere on $[0, 1]^4$ (`theorem_3b_sips_unit_uniqueness_open_interval_iff`).
- **Theorem 3C (Universal Finite-$p$ Weighted $L_p$ Power-Mean Blindness):**
  Let $M_{p,w}(r) := \left(\sum_{j=1}^4 w_j r_j^p\right)^{1/p}$ denote the true 1-homogeneous weighted $L_p$ power mean, with exact rational $p$-th power `lpPowerSum4 w r p` $= (M_{p,w}(r))^p$. For EVERY simplex weight vector $w$, EVERY finite integer exponent $p = k + 1 \ge 1$, and EVERY threshold $\tau > 0$ with $\tau^p > 1/4$ (equivalently $\tau > 4^{-1/p}$), there exists a catastrophic single-pillar crisis $c \in \{e_1, e_2, e_3, e_4\}$ with $\|c\|_\infty = 1$ yet $M_{p,w}(c) < \tau$ (`lpPowerSum4 w c p < tau^p`). Moreover, by Bernoulli's inequality (proved in Lean 4), the concrete threshold $\tau_p = 1 - \frac{1}{2p} \in [1/2, 1)$ satisfies $\tau_p^p \ge 1/2 > 1/4$ for EVERY finite $p \ge 1$, so EVERY finite $L_p$ power mean possesses a non-empty blind zone in $(0, 1)$ (witness: uniform $L_1, L_2, L_3$ all miss a Class I recall crisis $e_4$ at RED threshold $\tau = 0.70$; $L_4$ misses at $\tau = 0.875$).
- **Theorem 3D (De-Biased Safe-Zone Immunity):** Whenever all four de-biased safety pillars satisfy $r_k \le \tau$, `sipsInf r ≤ tau`.

---

## Theorem 4 — Exact Two-Quarter Weber-Effect / Media-Surge Double-Scaling Invariance

### Layer 1 Machine-Checked Theorems (`FDARadarCore.lean`)
Suppose two adjacent quarters $t-1$ and $t$ undergo arbitrary independent drug-level Weber/media reporting surges $(k_{t-1}, k_t) \in \mathbb{Q}_{>0}^2$ and secular FAERS background database growth $(m_{t-1}, m_t) \in \mathbb{Q}_{>0}^2$:
$$(a_s, b_s, c_s, d_s) \mapsto (k_s a_s, k_s b_s, m_s c_s, m_s d_s), \qquad s \in \{t-1, t\}.$$

- **Theorem 4A (Reaction-Share Velocity Two-Quarter Double Invariance):** `reactionShare tPrev > 0` and $\Delta^{\mathrm{share}}_t$ is identically invariant under ALL $(k_{t-1}, m_{t-1}, k_t, m_t) \in \mathbb{Q}_{>0}^4$.
- **Theorem 4B (PRR Velocity Two-Quarter Double Invariance):** `prr tPrev > 0` and $\Delta^{\mathrm{PRR}}_t = \mathrm{PRR}_t / \mathrm{PRR}_{t-1}$ is identically invariant under ALL $(k_{t-1}, m_{t-1}, k_t, m_t) \in \mathbb{Q}_{>0}^4$.
- **Theorem 4C (Exact Linear Divergence of Naive AE-Count Acceleration):** Naive AE-count velocity obeys $\Delta^{\mathrm{raw}}_t(k_t) = k_t \cdot (a_t / a_{t-1})$ identically; EVERY publicity multiplier $k_t > M a_{t-1} / a_t$ breaches alert threshold $M > 0$ (with concrete surge witness $k_0 > 1$) while $\Delta^{\mathrm{share}}_t$ and $\Delta^{\mathrm{PRR}}_t$ remain completely unchanged.
