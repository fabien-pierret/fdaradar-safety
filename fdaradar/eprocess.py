"""
Gamma-robust composite-null anytime-valid sequential e-process engine for quarterly FAERS.

Exact correspondence with `lean/FDARadarCore.lean` (Theorems 2A-2C) and Layer 2 finite-sample
Wilson upper confidence bound safeguarding for empirical comparator rates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .core import ContingencyTable, bcpnn_ic025, prr, prr_chi2, ror, ror_ci_95


def gamma_null_prob(gamma: float, r0: float) -> float:
    """
    Composite Gamma-null target-AE probability cap induced by scaling background odds by Gamma:
      p0(Gamma; r0) = (Gamma * r0) / (1 - r0 + Gamma * r0).
    Exact parity with `FDARadar.gammaNullProb` in lean/FDARadarCore.lean.
    """
    if not math.isfinite(gamma) or gamma < 1.0:
        raise ValueError(f"gamma must be finite and >= 1.0 (got {gamma})")
    if not math.isfinite(r0) or not (0.0 < r0 < 1.0):
        raise ValueError(f"r0 must lie strictly in (0, 1) (got {r0})")
    return (gamma * r0) / (1.0 - r0 + gamma * r0)


def wilson_upper_bound(k: float, n: float, z: float = 1.959963984540054) -> float:
    """One-sided Wilson score upper confidence bound on binomial proportion k / n (Layer 2 safeguard)."""
    if n <= 0.0:
        raise ValueError("n must be > 0")
    p_hat = max(0.0, min(1.0, k / n))
    z2 = z * z
    denom = 1.0 + z2 / n
    center = p_hat + z2 / (2.0 * n)
    rad = z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * n)) / n)
    return min(1.0 - 1e-12, max(1e-12, (center + rad) / denom))


def _logsumexp(xs: list[float]) -> float:
    m = max(xs)
    return m + math.log(sum(math.exp(x - m) for x in xs))


@dataclass(frozen=True)
class QuarterlyObservation:
    """Single quarterly FAERS contingency increment (a_t, b_t, c_t, d_t)."""

    quarter: str
    a: int  # Target drug + target AE in quarter t
    b: int  # Target drug + other AEs in quarter t
    c: int  # Other drugs + target AE in quarter t
    d: int  # Other drugs + other AEs in quarter t
    severe_pair: int = 0  # Death / life-threatening / hospitalization count for drug+AE
    severe_drug: int = 0  # Severe reports for target drug overall


@dataclass
class EProcessStep:
    quarter: str
    a: int
    b: int
    c: int
    d: int
    r0_pred: float
    p0_gamma: float
    log_e_increment: float
    log_wealth: float
    running_max_log_wealth: float
    anytime_p_value: float
    triggered: bool
    cum_ror: float
    cum_prr: float
    cum_chi2: float
    cum_ic025: float


@dataclass
class EProcessResult:
    gamma: float
    alpha: float
    threshold_log_e: float
    steps: list[EProcessStep] = field(default_factory=list)
    first_signal_quarter: str | None = None
    max_log_wealth: float = 0.0
    final_log_wealth: float = 0.0
    anytime_p_value: float = 1.0
    signal_detected: bool = False
    # Classical naive peeking comparison on the exact same quarterly stream
    naive_prr_first_quarter: str | None = None
    naive_ror_first_quarter: str | None = None
    naive_bcpnn_first_quarter: str | None = None


class SequentialEProcess:
    """
    Gamma-robust composite-null anytime-valid e-process using a convex mixture of quarterly
    binomial likelihood-ratio factors (Theorems 2A-BinomBatch, 2A-BatchMixture & 2B-Ville).

    For each quarter t with drug counts (a_t, b_t) and predictable background rate r0_t:
      p0_t = gamma_null_prob(gamma, r0_t)
      E_t  = sum_j w_j * (q_j / p0_t)^{a_t} * ((1 - q_j) / (1 - p0_t))^{b_t}
    where q_j = gamma_null_prob(m_j, p0_t) for alternative odds multipliers m_j > 1.
    By Theorem 2A-BatchMixture, E_{p <= p0_t}[E_t] <= 1 for EVERY quarter regardless of n_t,
    and by Theorem 2B-Ville, P(exists t <= T, M_t >= 1/alpha) <= alpha under optional stopping.
    """

    def __init__(
        self,
        gamma: float = 1.5,
        alpha: float = 0.05,
        alt_odds_multipliers: tuple[float, ...] = (1.35, 1.8, 2.5, 4.0, 7.0),
        use_wilson_ucb: bool = True,
        min_drug_reports_per_quarter: int = 5,
        min_cum_cases: int = 3,
    ) -> None:
        if gamma < 1.0:
            raise ValueError("gamma must be >= 1.0")
        if not (0.0 < alpha < 1.0):
            raise ValueError("alpha must lie in (0, 1)")
        if not alt_odds_multipliers or any(m <= 1.0 for m in alt_odds_multipliers):
            raise ValueError("alt_odds_multipliers must be non-empty with values > 1.0")
        self.gamma = gamma
        self.alpha = alpha
        self.alt_odds_multipliers = alt_odds_multipliers
        self.use_wilson_ucb = use_wilson_ucb
        self.min_drug_reports_per_quarter = min_drug_reports_per_quarter
        self.min_cum_cases = min_cum_cases

    def run(self, quarters: list[QuarterlyObservation]) -> EProcessResult:
        """Run sequential e-process alongside classical repeated-peeking baselines on quarterly data."""
        threshold_log = math.log(1.0 / self.alpha)
        weights = [1.0 / len(self.alt_odds_multipliers)] * len(self.alt_odds_multipliers)
        log_weights = [math.log(w) for w in weights]

        log_wealth = 0.0
        running_max = 0.0
        first_signal: str | None = None
        naive_prr_q: str | None = None
        naive_ror_q: str | None = None
        naive_bcpnn_q: str | None = None

        cum_a = cum_b = cum_c = cum_d = 0
        # Predictable background history (strictly F_{t-1} whenever prior quarters exist)
        prev_c = prev_d = 0
        steps: list[EProcessStep] = []

        for obs in quarters:
            cum_a += obs.a
            cum_b += obs.b
            cum_c += obs.c
            cum_d += obs.d

            # Compute cumulative classical disproportionality metrics for benchmarking
            tbl_cum = ContingencyTable.from_counts(cum_a, cum_b, cum_c, cum_d)
            c_ror = ror(tbl_cum)
            c_ror_lo, _ = ror_ci_95(tbl_cum)
            c_prr = prr(tbl_cum)
            c_chi2 = prr_chi2(tbl_cum, yates=True)
            c_ic025 = bcpnn_ic025(tbl_cum)

            # Classical repeated-peeking baselines (Evans 2001, Rothman 2004, Bate 1998)
            if naive_prr_q is None and cum_a >= 3 and c_prr >= 2.0 and c_chi2 >= 4.0:
                naive_prr_q = obs.quarter
            if naive_ror_q is None and cum_a >= 3 and c_ror_lo > 1.0:
                naive_ror_q = obs.quarter
            if naive_bcpnn_q is None and cum_a >= 3 and c_ic025 > 0.0:
                naive_bcpnn_q = obs.quarter

            # Predictable background baseline r0_t: use lagged comparator history when available,
            # safeguarded by Wilson upper confidence bound (Layer 2).
            bg_c = prev_c if (prev_c + prev_d) >= 1000 else obs.c
            bg_d = prev_d if (prev_c + prev_d) >= 1000 else obs.d
            bg_n = bg_c + bg_d

            n_drug_q = obs.a + obs.b
            if n_drug_q < self.min_drug_reports_per_quarter or bg_n < 100 or bg_c <= 0:
                # Zero-bet pass step: E_t = 1 (log E_t = 0) preserves exact supermartingale property
                r0_pred = max(1e-6, (bg_c + 0.5) / (bg_n + 1.0))
                p0_g = gamma_null_prob(self.gamma, min(0.999, r0_pred))
                log_inc = 0.0
            else:
                if self.use_wilson_ucb:
                    r0_pred = wilson_upper_bound(bg_c, bg_n, z=1.959963984540054)
                else:
                    r0_pred = max(1e-8, min(1.0 - 1e-8, bg_c / bg_n))
                p0_g = gamma_null_prob(self.gamma, r0_pred)
                # Compute log convex mixture of quarterly binomial likelihood ratios
                # Clip extreme single-quarter log increments gently? NO! Pure exact mixture LR
                # preserves exact E[E_t] <= 1 without distortion (log-sum-exp prevents overflow).
                comp_logs: list[float] = []
                for lw, mult in zip(log_weights, self.alt_odds_multipliers):
                    q_j = gamma_null_prob(mult, p0_g)
                    # Guard against extreme numerical underflow at q_j -> 1
                    q_j = min(1.0 - 1e-12, max(p0_g + 1e-12, q_j))
                    ll = (
                        obs.a * (math.log(q_j) - math.log(p0_g))
                        + obs.b * (math.log1p(-q_j) - math.log1p(-p0_g))
                    )
                    comp_logs.append(lw + ll)
                log_inc = _logsumexp(comp_logs)

            log_wealth += log_inc
            if log_wealth > running_max:
                running_max = log_wealth

            triggered_now = (running_max >= threshold_log) and (cum_a >= self.min_cum_cases)
            if first_signal is None and triggered_now:
                first_signal = obs.quarter

            anytime_p = min(1.0, math.exp(-running_max)) if running_max > 0.0 else 1.0

            steps.append(
                EProcessStep(
                    quarter=obs.quarter,
                    a=obs.a,
                    b=obs.b,
                    c=obs.c,
                    d=obs.d,
                    r0_pred=r0_pred,
                    p0_gamma=p0_g,
                    log_e_increment=log_inc,
                    log_wealth=log_wealth,
                    running_max_log_wealth=running_max,
                    anytime_p_value=anytime_p,
                    triggered=triggered_now,
                    cum_ror=c_ror,
                    cum_prr=c_prr,
                    cum_chi2=c_chi2,
                    cum_ic025=c_ic025,
                )
            )
            prev_c += obs.c
            prev_d += obs.d

        final_p = min(1.0, math.exp(-running_max)) if running_max > 0.0 else 1.0
        return EProcessResult(
            gamma=self.gamma,
            alpha=self.alpha,
            threshold_log_e=threshold_log,
            steps=steps,
            first_signal_quarter=first_signal,
            max_log_wealth=running_max,
            final_log_wealth=log_wealth,
            anytime_p_value=final_p,
            signal_detected=first_signal is not None,
            naive_prr_first_quarter=naive_prr_q,
            naive_ror_first_quarter=naive_ror_q,
            naive_bcpnn_first_quarter=naive_bcpnn_q,
        )
