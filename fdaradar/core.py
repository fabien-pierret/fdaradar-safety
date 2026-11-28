"""
Deterministic 2x2 pharmacovigilance disproportionality, Manski-Rosenbaum sensitivity
envelopes, breakdown points, and Weber-invariant velocities.

Exact numerical parity with `lean/FDARadarCore.lean` (Theorems 1A-1C and 4A-4C).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ContingencyTable:
    """Strictly positive 2x2 FAERS contingency table (a, b, c, d)."""

    a: float  # Target drug + target adverse event
    b: float  # Target drug + all other adverse events
    c: float  # Comparator drugs + target adverse event
    d: float  # Comparator drugs + all other adverse events

    def __post_init__(self) -> None:
        for name, val in (("a", self.a), ("b", self.b), ("c", self.c), ("d", self.d)):
            if not math.isfinite(val) or val <= 0.0:
                raise ValueError(f"ContingencyTable cell '{name}' must be finite and > 0 (got {val})")

    @property
    def n_drug(self) -> float:
        return self.a + self.b

    @property
    def n_comp(self) -> float:
        return self.c + self.d

    @property
    def total(self) -> float:
        return self.a + self.b + self.c + self.d

    @classmethod
    def from_counts(cls, a: int | float, b: int | float, c: int | float, d: int | float, continuity: float = 0.5) -> "ContingencyTable":
        """Build a positive table, applying Haldane-Anscombe continuity correction only if any cell is 0."""
        if min(a, b, c, d) < 0:
            raise ValueError("Counts must be non-negative")
        if min(a, b, c, d) == 0:
            return cls(a + continuity, b + continuity, c + continuity, d + continuity)
        return cls(float(a), float(b), float(c), float(d))


@dataclass(frozen=True)
class ManskiBounds:
    """Sharp Manski-Rosenbaum partial-identification interval and breakdown points."""

    ror_obs: float
    ror_low: float
    ror_high: float
    prr_obs: float
    prr_low: float
    prr_high: float
    gamma1: float
    gamma0: float
    gamma_star_ror_tau2: float
    gamma_star_prr_tau2: float
    gamma_star_prr_unity: float


def ror(t: ContingencyTable) -> float:
    """Reporting Odds Ratio: ROR = (a * d) / (b * c)."""
    return (t.a * t.d) / (t.b * t.c)


def prr(t: ContingencyTable) -> float:
    """Proportional Reporting Ratio: PRR = [a(c + d)] / [c(a + b)]."""
    return (t.a * (t.c + t.d)) / (t.c * (t.a + t.b))


def ror_ci_95(t: ContingencyTable, z: float = 1.959963984540054) -> tuple[float, float]:
    """Asymptotic Wald 95% confidence interval for ROR (Rothman et al. 2004)."""
    val = ror(t)
    se = math.sqrt(1.0 / t.a + 1.0 / t.b + 1.0 / t.c + 1.0 / t.d)
    return (math.exp(math.log(val) - z * se), math.exp(math.log(val) + z * se))


def prr_chi2(t: ContingencyTable, yates: bool = True) -> float:
    """Pearson / Yates-corrected chi-squared statistic for 2x2 disproportionality (Evans et al. 2001)."""
    n = t.total
    diff = abs(t.a * t.d - t.b * t.c)
    if yates:
        diff = max(0.0, diff - 0.5 * n)
    denom = (t.a + t.b) * (t.c + t.d) * (t.a + t.c) * (t.b + t.d)
    return (n * diff * diff) / denom


def bcpnn_ic025(t: ContingencyTable) -> float:
    """
    BCPNN Information Component lower 95% credibility bound IC_025 (Bate et al. 1998; Norén 2013).
    Uses Gamma-Poisson shrinkage prior alpha = 0.5, beta = 0.5:
      IC = log2((a + 0.5) / (E + 0.5)),  E = (a + b)(a + c) / N,
      IC_025 ≈ IC - 3.3 * (a + 0.5)^(-1/2) - 2.0 * (a + 0.5)^(-3/2).
    """
    expected = (t.a + t.b) * (t.a + t.c) / t.total
    ic = math.log2((t.a + 0.5) / (expected + 0.5))
    ap = t.a + 0.5
    return ic - 3.3 * (ap ** -0.5) - 2.0 * (ap ** -1.5)


def manski_rosenbaum_ror_bounds(t: ContingencyTable, gamma: float) -> tuple[float, float]:
    """
    Sharp Manski-Rosenbaum ROR bounds under interaction distortion Gamma >= 1
    (Theorem 1B-ROR in lean/FDARadarCore.lean).
    """
    if not math.isfinite(gamma) or gamma < 1.0:
        raise ValueError(f"gamma must be finite and >= 1.0 (got {gamma})")
    val = ror(t)
    return (val / gamma, gamma * val)


def manski_rosenbaum_prr_bounds(
    t: ContingencyTable, gamma1: float, gamma0: float = 1.0
) -> tuple[float, float]:
    """
    General 2-parameter sharp Manski-Rosenbaum PRR bounds without assuming background parity
    (Theorem 1B-PRR-General in lean/FDARadarCore.lean; gamma0 = 1.0 recovers background parity).
    """
    if not math.isfinite(gamma1) or gamma1 < 1.0:
        raise ValueError(f"gamma1 must be finite and >= 1.0 (got {gamma1})")
    if not math.isfinite(gamma0) or gamma0 < 1.0:
        raise ValueError(f"gamma0 must be finite and >= 1.0 (got {gamma0})")
    low = (t.a * (gamma0 * t.c + t.d)) / (gamma0 * t.c * (t.a + gamma1 * t.b))
    high = (gamma1 * t.a * (t.c + gamma0 * t.d)) / (t.c * (gamma1 * t.a + t.b))
    return (low, high)


def breakdown_points(t: ContingencyTable, tau: float = 2.0) -> tuple[float, float, float]:
    """
    Exact differential notoriety breakdown points (Theorem 1B-Breakdown & Unity Identity):
      - gamma_star_ror(tau)   = (a * d) / (tau * b * c)
      - gamma_star_prr(tau)   = [a * (c + d - tau * c)] / (tau * b * c)
      - gamma_star_prr(1.0)   = ror(t)  (Exact Unity Breakdown Identity)
    """
    if not math.isfinite(tau) or tau <= 0.0:
        raise ValueError(f"tau must be finite and > 0 (got {tau})")
    g_ror = (t.a * t.d) / (tau * t.b * t.c)
    g_prr = (t.a * (t.c + t.d - tau * t.c)) / (tau * t.b * t.c)
    g_unity = (t.a * (t.c + t.d - t.c)) / (t.b * t.c)
    return (g_ror, g_prr, g_unity)


def full_manski_analysis(
    t: ContingencyTable, gamma1: float = 1.5, gamma0: float = 1.0, tau: float = 2.0
) -> ManskiBounds:
    """Compute observed ROR/PRR, sharp Manski-Rosenbaum intervals, and breakdown points."""
    r_lo, r_hi = manski_rosenbaum_ror_bounds(t, gamma1 * gamma0)
    p_lo, p_hi = manski_rosenbaum_prr_bounds(t, gamma1, gamma0)
    g_ror, g_prr, g_unity = breakdown_points(t, tau=tau)
    return ManskiBounds(
        ror_obs=ror(t),
        ror_low=r_lo,
        ror_high=r_hi,
        prr_obs=prr(t),
        prr_low=p_lo,
        prr_high=p_hi,
        gamma1=gamma1,
        gamma0=gamma0,
        gamma_star_ror_tau2=g_ror,
        gamma_star_prr_tau2=g_prr,
        gamma_star_prr_unity=g_unity,
    )


def reaction_share(t: ContingencyTable) -> float:
    """Drug-level reaction share a / (a + b) (Theorem 4A)."""
    return t.a / (t.a + t.b)


def share_velocity(prev_t: ContingencyTable, curr_t: ContingencyTable) -> float:
    """Weber-effect / media-surge double-scaling-invariant reaction-share velocity."""
    return reaction_share(curr_t) / reaction_share(prev_t)


def prr_velocity(prev_t: ContingencyTable, curr_t: ContingencyTable) -> float:
    """Double-scaling-invariant PRR velocity."""
    return prr(curr_t) / prr(prev_t)


def raw_count_velocity(prev_t: ContingencyTable, curr_t: ContingencyTable) -> float:
    """Naive raw AE-count velocity a_curr / a_prev (diverges linearly under media surges)."""
    return curr_t.a / prev_t.a
