"""
FDARadar — Anytime-Valid Sequential Pharmacovigilance & FDA Safety-Signal Auditor.

Formally verified algebraic core (Lean 4.36.0, 0 sorry, 48 public theorems) combining:
  1. Sharp Manski-Rosenbaum differential underreporting sensitivity envelopes for ROR & PRR;
  2. Gamma-robust composite-null anytime-valid sequential e-processes (Ville's inequality);
  3. Weber-effect / media-surge double-scaling-invariant quarterly velocity;
  4. 4-pillar Chebyshev minimax safety veto (SIPS_infty).
"""

from .core import (
    ContingencyTable,
    ManskiBounds,
    bcpnn_ic025,
    breakdown_points,
    full_manski_analysis,
    manski_rosenbaum_prr_bounds,
    manski_rosenbaum_ror_bounds,
    prr,
    prr_chi2,
    prr_velocity,
    raw_count_velocity,
    reaction_share,
    ror,
    ror_ci_95,
    share_velocity,
)
from .eprocess import (
    EProcessResult,
    QuarterlyObservation,
    SequentialEProcess,
    gamma_null_prob,
    wilson_upper_bound,
)
from .sips import (
    PillarScores,
    SafetyAuditReport,
    classify_regime,
    compute_safety_audit,
    lp_power_mean,
    sips_inf,
)

__version__ = "0.1.0"
__all__ = [
    "ContingencyTable",
    "ManskiBounds",
    "ror",
    "prr",
    "ror_ci_95",
    "prr_chi2",
    "bcpnn_ic025",
    "manski_rosenbaum_ror_bounds",
    "manski_rosenbaum_prr_bounds",
    "breakdown_points",
    "full_manski_analysis",
    "reaction_share",
    "share_velocity",
    "prr_velocity",
    "raw_count_velocity",
    "gamma_null_prob",
    "wilson_upper_bound",
    "QuarterlyObservation",
    "EProcessResult",
    "SequentialEProcess",
    "PillarScores",
    "SafetyAuditReport",
    "sips_inf",
    "lp_power_mean",
    "classify_regime",
    "compute_safety_audit",
]
