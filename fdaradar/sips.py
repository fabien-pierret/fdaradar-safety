"""
4-Pillar Chebyshev Minimax Safety Veto (SIPS_infty) & Traffic-Light Classification.

Exact parity with `lean/FDARadarCore.lean` (Theorems 3A-3D) and `docs/THEORY_FDARADAR.md`:
  - GREEN  : [0, 40]     (sips_inf <= 0.40)
  - ORANGE : (40, 70]    (0.40 < sips_inf <= 0.70)
  - RED    : (70, 100]   (sips_inf > 0.70)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .core import ContingencyTable, full_manski_analysis, reaction_share
from .eprocess import EProcessResult, QuarterlyObservation


def _clamp01(x: float) -> float:
    if not math.isfinite(x):
        return 0.0
    return max(0.0, min(1.0, x))


def sips_inf(r1: float, r2: float, r3: float, r4: float) -> float:
    """Chebyshev minimax safety score SIPS_infty(r) = max(r1, r2, r3, r4) in [0, 1]."""
    return max(_clamp01(r1), _clamp01(r2), _clamp01(r3), _clamp01(r4))


def lp_power_mean(
    r: tuple[float, float, float, float],
    w: tuple[float, float, float, float] = (0.25, 0.25, 0.25, 0.25),
    p: float = 1.0,
) -> float:
    """True 1-homogeneous weighted L_p power mean M_{p,w}(r) = (sum_k w_k r_k^p)^(1/p)."""
    if p < 1.0:
        raise ValueError("p must be >= 1.0")
    if abs(sum(w) - 1.0) > 1e-9 or any(wk < 0.0 for wk in w):
        raise ValueError("weights must lie on the unit simplex")
    s = sum(wk * (_clamp01(rk) ** p) for wk, rk in zip(w, r))
    return s ** (1.0 / p)


def classify_regime(score_0_100: float) -> str:
    """Gap-free traffic-light regime matching Lean 4 closed-safe (<= tau) / strict-alert (> tau)."""
    if score_0_100 <= 40.0:
        return "GREEN"
    if score_0_100 <= 70.0:
        return "ORANGE"
    return "RED"


@dataclass(frozen=True)
class PillarScores:
    p1_disproportionality: float  # [0, 1] Gamma-robust e-process + Manski ROR_low/PRR_low
    p2_acceleration: float        # [0, 1] Weber-invariant reaction-share quarterly acceleration
    p3_severity: float            # [0, 1] Clinical severity escalation (death/life-threat/hosp)
    p4_concordance: float         # [0, 1] FDA enforcement recalls + boxed warning + CT safety terms

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (
            self.p1_disproportionality,
            self.p2_acceleration,
            self.p3_severity,
            self.p4_concordance,
        )


@dataclass(frozen=True)
class SafetyAuditReport:
    drug: str
    reaction: str
    sips_score_0_100: float
    regime: str
    dominant_pillar: str
    pillars: PillarScores
    pillar_regimes: dict[str, str]
    ror_obs: float
    ror_low_gamma: float
    prr_obs: float
    prr_low_gamma: float
    gamma_star_ror_tau2: float
    gamma_star_prr_tau2: float
    max_log_evalue: float
    anytime_p_value: float
    first_eprocess_quarter: str | None
    share_velocity_ratio: float
    severity_rate_pair: float
    severity_rate_drug: float
    class1_recalls: int
    class2_recalls: int
    has_boxed_warning: bool
    ct_safety_terminations: int
    lp1_score_0_100: float
    lp2_score_0_100: float


def compute_safety_audit(
    drug: str,
    reaction: str,
    quarters: list[QuarterlyObservation],
    eproc_result: EProcessResult,
    class1_recalls: int = 0,
    class2_recalls: int = 0,
    has_boxed_warning: bool = False,
    ct_safety_terminations: int = 0,
    gamma: float = 1.5,
) -> SafetyAuditReport:
    """
    Compute the 4 normalized safety pillars and exact SIPS_infty minimax safety score (0-100).

    - Pillar 1 (Disproportionality & Anytime-Valid E-Process):
      Combines normalized Gamma-robust log e-process wealth relative to log(1/alpha) and
      Manski-Rosenbaum lower bound ROR_low(Gamma) & PRR_low(Gamma).
    - Pillar 2 (Notoriety-Corrected Quarterly Acceleration):
      Computes Weber-invariant reaction-share ratio of the recent 4-quarter window vs the
      preceding baseline window (immune to brand-wide publicity surges by Theorem 4A).
    - Pillar 3 (Clinical Severity Escalation):
      Evaluates severe clinical outcome share (death / life-threatening / hospitalization)
      among drug+AE reports when paired with non-trivial disproportionality (ROR_obs > 1.2)
      or elevated excess severity over the drug's overall severe baseline.
    - Pillar 4 (Regulatory & ClinicalTrials Concordance):
      Integrates live FDA enforcement recalls (Class I / Class II), FDA SPL boxed warning
      presence, and safety/toxicity-terminated ClinicalTrials.gov studies.
    """
    cum_a = sum(q.a for q in quarters)
    cum_b = sum(q.b for q in quarters)
    cum_c = sum(q.c for q in quarters)
    cum_d = sum(q.d for q in quarters)
    tbl = ContingencyTable.from_counts(cum_a, cum_b, cum_c, cum_d)
    manski = full_manski_analysis(tbl, gamma1=gamma, gamma0=1.0, tau=2.0)

    # --- Pillar 1: Gamma-robust Disproportionality & Anytime-Valid E-Process ---
    # Crossing Ville threshold log(1/alpha) maps cleanly into > 0.70 (RED zone);
    # smooth saturation above 2.5x threshold.
    thresh = max(1e-6, eproc_result.threshold_log_e)
    if eproc_result.max_log_wealth <= 0.0:
        e_score = 0.0
    elif eproc_result.max_log_wealth < thresh:
        e_score = 0.68 * (eproc_result.max_log_wealth / thresh)
    else:
        excess = (eproc_result.max_log_wealth - thresh) / (2.0 * thresh)
        e_score = 0.72 + 0.28 * (1.0 - math.exp(-excess))

    # Manski-Rosenbaum ROR_low(Gamma) corroboration (prevents small-N saturation or zero-wealth miss)
    if manski.ror_low <= 1.0:
        m_score = 0.20 * max(0.0, manski.ror_low)
    else:
        m_score = min(1.0, 0.20 + 0.55 * (math.log(manski.ror_low) / math.log(4.0)))
    # Require minimum case support (>= 3 cumulative cases) for Pillar 1 RED
    p1 = _clamp01(max(e_score, m_score) if cum_a >= 3 else min(0.35, max(e_score, m_score)))

    # --- Pillar 2: Weber-Invariant Quarterly Reaction-Share Acceleration ---
    # Compare peak recent 4-quarter share vs prior baseline share (using Theorem 4A invariant ratio)
    valid_q = [q for q in quarters if (q.a + q.b) >= 10]
    share_vel = 1.0
    if len(valid_q) >= 6:
        best_vel = 1.0
        for idx in range(4, len(valid_q)):
            prev_win = valid_q[max(0, idx - 8) : idx]
            curr_win = valid_q[idx : min(len(valid_q), idx + 4)]
            pa, pb = sum(x.a for x in prev_win), sum(x.b for x in prev_win)
            ca, cb = sum(x.a for x in curr_win), sum(x.b for x in curr_win)
            if pa >= 5 and ca >= 15 and (pa + pb) >= 100 and (ca + cb) >= 100:
                t_prev = ContingencyTable.from_counts(pa, pb, 10, 1000)
                t_curr = ContingencyTable.from_counts(ca, cb, 10, 1000)
                v = reaction_share(t_curr) / reaction_share(t_prev)
                if v > best_vel:
                    best_vel = v
        share_vel = best_vel
    if share_vel <= 1.15:
        p2 = _clamp01(0.15 * max(0.0, share_vel - 0.5))
    else:
        # 2.0x reaction-share surge -> ~0.58 ORANGE; >= 3.0x surge -> > 0.72 RED
        p2 = _clamp01(0.25 + 0.48 * math.log(share_vel) / math.log(2.6))
    # Gate out sparse acceleration noise when observed ROR < 1.0 or low case volume
    if manski.ror_obs < 1.0:
        p2 = min(p2, 0.35)
    elif cum_a < 150 and manski.ror_low < 1.0:
        p2 = min(p2, 0.55)

    # --- Pillar 3: Clinical Severity Escalation (Death / Life-Threatening / Hospitalization) ---
    tot_sev_pair = sum(q.severe_pair for q in quarters)
    tot_sev_drug = sum(q.severe_drug for q in quarters)
    sev_rate_pair = (tot_sev_pair / cum_a) if cum_a > 0 else 0.0
    sev_rate_drug = (tot_sev_drug / (cum_a + cum_b)) if (cum_a + cum_b) > 0 else 0.0
    if cum_a < 5 or manski.ror_obs < 1.2:
        # High baseline severity of an unrelated background event (e.g. MI on levothyroxine)
        # must NOT false-alarm without excess disproportionality!
        p3 = _clamp01(0.30 * sev_rate_pair)
    else:
        # Combine absolute severity fraction of the disproportionate AE + excess over drug baseline
        excess_sev = max(0.0, sev_rate_pair - sev_rate_drug)
        raw_p3 = 0.55 * sev_rate_pair + 0.65 * excess_sev
        # Scale by disproportionality credibility factor in [0.5, 1.0]
        cred = min(1.0, 0.5 + 0.5 * min(1.0, (manski.ror_obs - 1.2) / 1.8))
        p3 = _clamp01(raw_p3 * cred)

    # --- Pillar 4: Regulatory & ClinicalTrials Concordance ---
    # Systemic Class I / carcinogen-contamination recall is a single-pillar catastrophic safety
    # crisis (Theorem 3C: e4 -> RED > 70 unilaterally, even before FAERS counts accumulate!).
    # ClinicalTrials safety terminations require corroboration (ROR_obs >= 1.0) so generic
    # background drugs in combo oncology trials do not trigger spurious RED alarms on unrelated AEs.
    p4 = 0.0
    if class1_recalls >= 1:
        p4 = max(p4, min(1.0, 0.84 + 0.05 * min(3, class1_recalls)))
    elif class2_recalls >= 5:
        p4 = max(p4, 0.35)
    elif class2_recalls >= 1:
        p4 = max(p4, 0.20)

    if has_boxed_warning:
        p4 = max(p4, 0.62 if (manski.ror_low > 1.5 or ct_safety_terminations >= 3) else 0.38)
    if ct_safety_terminations >= 5 and manski.ror_obs >= 1.0:
        p4 = max(p4, 0.76)
    elif ct_safety_terminations >= 2:
        p4 = max(p4, 0.74 if manski.ror_low > 1.5 else (0.52 if manski.ror_obs >= 1.0 else 0.36))
    elif ct_safety_terminations == 1:
        p4 = max(p4, 0.42 if manski.ror_obs >= 1.0 else 0.25)
    p4 = _clamp01(p4)

    pillars = PillarScores(
        p1_disproportionality=round(p1, 4),
        p2_acceleration=round(p2, 4),
        p3_severity=round(p3, 4),
        p4_concordance=round(p4, 4),
    )
    score_unit = sips_inf(*pillars.as_tuple())
    score_100 = round(100.0 * score_unit, 1)
    regime = classify_regime(score_100)

    pillar_map = {
        "disproportionality_eprocess": pillars.p1_disproportionality,
        "notoriety_adjusted_acceleration": pillars.p2_acceleration,
        "clinical_severity": pillars.p3_severity,
        "regulatory_trial_concordance": pillars.p4_concordance,
    }
    dominant = max(pillar_map, key=lambda k: pillar_map[k])
    pillar_regimes = {k: classify_regime(round(100.0 * v, 1)) for k, v in pillar_map.items()}

    return SafetyAuditReport(
        drug=drug.upper(),
        reaction=reaction.upper(),
        sips_score_0_100=score_100,
        regime=regime,
        dominant_pillar=dominant,
        pillars=pillars,
        pillar_regimes=pillar_regimes,
        ror_obs=round(manski.ror_obs, 4),
        ror_low_gamma=round(manski.ror_low, 4),
        prr_obs=round(manski.prr_obs, 4),
        prr_low_gamma=round(manski.prr_low, 4),
        gamma_star_ror_tau2=round(manski.gamma_star_ror_tau2, 4),
        gamma_star_prr_tau2=round(manski.gamma_star_prr_tau2, 4),
        max_log_evalue=round(eproc_result.max_log_wealth, 4),
        anytime_p_value=eproc_result.anytime_p_value,
        first_eprocess_quarter=eproc_result.first_signal_quarter,
        share_velocity_ratio=round(share_vel, 4),
        severity_rate_pair=round(sev_rate_pair, 4),
        severity_rate_drug=round(sev_rate_drug, 4),
        class1_recalls=class1_recalls,
        class2_recalls=class2_recalls,
        has_boxed_warning=has_boxed_warning,
        ct_safety_terminations=ct_safety_terminations,
        lp1_score_0_100=round(100.0 * lp_power_mean(pillars.as_tuple(), p=1.0), 1),
        lp2_score_0_100=round(100.0 * lp_power_mean(pillars.as_tuple(), p=2.0), 1),
    )
