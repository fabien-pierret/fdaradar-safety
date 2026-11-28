"""
Comprehensive unit & algebraic-parity test suite for `fdaradar`.
Verifies exact numerical parity with all 4 Lean 4 theorem families in `lean/FDARadarCore.lean`,
plus openFDA parser edge cases and sequential Type-I error control.
"""

from __future__ import annotations

import math
import random
import pytest

from fdaradar import (
    ContingencyTable,
    QuarterlyObservation,
    SequentialEProcess,
    bcpnn_ic025,
    breakdown_points,
    classify_regime,
    compute_safety_audit,
    gamma_null_prob,
    lp_power_mean,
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
    sips_inf,
    wilson_upper_bound,
)
from fdaradar.openfda_client import (
    aggregate_daily_to_quarterly,
    date_to_quarter,
    parse_ct_safety_terminations,
    parse_enforcement_recalls,
    parse_label_boxed_warning,
    quarter_diff,
)


def test_theorem_1a_ror_product_double_invariance_and_prr_event_bias():
    t = ContingencyTable(20, 180, 20, 1980)
    # Product-form reporting rates rho = (aD*bE, aD*bO, aO*bE, aO*bO)
    aD, aO, bE, bO = 0.8, 0.4, 1.0, 0.5
    obs = ContingencyTable(aD * bE * t.a, aD * bO * t.b, aO * bE * t.c, aO * bO * t.d)
    assert math.isclose(ror(obs), ror(t), rel_tol=1e-12)
    # Exact universal PRR distortion formula (Theorem 1A-PRR-EventBias)
    expected_diff = (t.a * (bE - bO) * (t.b * t.c - t.a * t.d)) / (
        t.c * (bE * t.a + bO * t.b) * (t.a + t.b)
    )
    assert math.isclose(prr(obs) - prr(t), expected_diff, rel_tol=1e-12)
    assert prr(obs) < prr(t)  # Severe event over-reporting attenuates PRR on positive signal


def test_theorem_1b_manski_rosenbaum_sharp_envelopes_and_unity_breakdown():
    # Matches Lean witness_theorem_1_manski_rosenbaum exactly
    t_true = ContingencyTable(80, 1840, 800, 199200)
    obs = ContingencyTable(1.0 * 80, 0.5 * 1840, 0.5 * 800, 0.5 * 199200)
    r_lo, r_hi = manski_rosenbaum_ror_bounds(obs, gamma=2.0)
    p_lo, p_hi = manski_rosenbaum_prr_bounds(obs, gamma1=2.0, gamma0=1.0)
    assert math.isclose(r_lo, ror(t_true), rel_tol=1e-12)
    assert math.isclose(p_lo, prr(t_true), rel_tol=1e-12)
    assert r_lo <= ror(t_true) <= r_hi
    assert p_lo <= prr(t_true) <= p_hi

    # General 2-parameter PRR envelope without background parity
    obs2 = ContingencyTable(0.9 * 80, 0.45 * 1840, 0.8 * 800, 0.4 * 199200)
    p2_lo, p2_hi = manski_rosenbaum_prr_bounds(obs2, gamma1=2.0, gamma0=2.0)
    assert p2_lo <= prr(t_true) <= p2_hi

    # Exact Unity Breakdown Identity & strict PRR conservatism for tau > 1
    g_ror, g_prr, g_unity = breakdown_points(obs, tau=2.0)
    assert math.isclose(g_unity, ror(obs), rel_tol=1e-12)
    expected_gap = (obs.a * (2.0 - 1.0)) / (2.0 * obs.b)
    assert math.isclose(g_ror - g_prr, expected_gap, rel_tol=1e-12)
    assert g_prr < g_ror


def test_theorem_1c_exact_ror_minus_prr_ordering():
    t = ContingencyTable(45, 500, 120, 99880)
    diff = ror(t) - prr(t)
    exact = (t.a * (t.a * t.d - t.b * t.c)) / (t.b * t.c * (t.a + t.b))
    assert math.isclose(diff, exact, rel_tol=1e-12)
    assert prr(t) < ror(t)


def test_theorem_2a_gamma_null_odds_scaling_and_eprocess_null_control():
    r0 = 0.02
    g = 2.0
    p0 = gamma_null_prob(g, r0)
    assert math.isclose(p0 / (1.0 - p0), g * (r0 / (1.0 - r0)), rel_tol=1e-12)

    # Monte Carlo empirical verification of Ville's inequality under composite Gamma-null
    rng = random.Random(20261127)
    n_trials = 250
    false_alarms_eproc = 0
    false_alarms_naive_ror = 0
    for _ in range(n_trials):
        quarters = []
        # True reporting probability equals the Gamma-null boundary p0 (worst-case null!)
        p_true = gamma_null_prob(1.5, 0.01)
        for q_i in range(20):
            n_d = 400
            a = sum(1 for _ in range(n_d) if rng.random() < p_true)
            b = n_d - a
            c = 1000
            d = 99000
            quarters.append(QuarterlyObservation(f"{2015 + q_i // 4}Q{(q_i % 4) + 1}", a, b, c, d))
        res = SequentialEProcess(gamma=1.5, alpha=0.05, use_wilson_ucb=False).run(quarters)
        if res.signal_detected:
            false_alarms_eproc += 1
        if res.naive_ror_first_quarter is not None:
            false_alarms_naive_ror += 1
    # Ville bound guarantees <= 5% (with finite MC variance, well below 8%), while naive ROR explodes under Gamma=1.5 notoriety
    assert false_alarms_eproc / n_trials <= 0.08
    assert false_alarms_naive_ror / n_trials >= 0.50


def test_theorem_2a_eprocess_detects_true_signal_rapidly():
    quarters = [
        QuarterlyObservation(f"{2018 + i // 4}Q{(i % 4) + 1}", a=25, b=475, c=500, d=99500)
        for i in range(12)
    ]
    res = SequentialEProcess(gamma=1.5, alpha=0.05).run(quarters)
    assert res.signal_detected is True
    assert res.first_signal_quarter == "2018Q1"
    assert res.anytime_p_value < 1e-6


def test_theorem_3_sips_minimax_vs_lp_power_mean_blindness():
    # Single-pillar catastrophic Class I FDA recall crisis e4 = (0, 0, 0, 1)
    e4 = (0.0, 0.0, 0.0, 1.0)
    assert sips_inf(*e4) == 1.0
    assert classify_regime(100.0 * sips_inf(*e4)) == "RED"

    # Uniform L1, L2, L3 power means all miss RED threshold 0.70 (Theorem 3C)
    for p in (1.0, 2.0, 3.0):
        m_p = lp_power_mean(e4, p=p)
        assert m_p < 0.70
        assert classify_regime(100.0 * m_p) != "RED"
    # L4 power mean is 0.25^(1/4) ≈ 0.7071 -> misses threshold 0.875 (matching Lean Witness 3)
    assert lp_power_mean(e4, p=4.0) < 0.875

    # Gap-free traffic-light boundaries matching Lean closed-safe (<= tau)
    assert classify_regime(0.0) == "GREEN"
    assert classify_regime(40.0) == "GREEN"
    assert classify_regime(40.1) == "ORANGE"
    assert classify_regime(69.5) == "ORANGE"
    assert classify_regime(70.0) == "ORANGE"
    assert classify_regime(70.1) == "RED"


def test_theorem_4_two_quarter_weber_double_scaling_invariance():
    t_prev = ContingencyTable(20, 980, 200, 99800)
    t_curr = ContingencyTable(30, 970, 200, 99800)
    t_prev_scaled = ContingencyTable(3 * 20, 3 * 980, 4 * 200, 4 * 99800)
    t_curr_scaled = ContingencyTable(5 * 30, 5 * 970, 2 * 200, 2 * 99800)

    assert math.isclose(share_velocity(t_prev_scaled, t_curr_scaled), 1.5, rel_tol=1e-12)
    assert math.isclose(
        share_velocity(t_prev_scaled, t_curr_scaled),
        share_velocity(t_prev, t_curr),
        rel_tol=1e-12,
    )
    assert math.isclose(
        prr_velocity(t_prev_scaled, t_curr_scaled),
        prr_velocity(t_prev, t_curr),
        rel_tol=1e-12,
    )
    # Naive raw count velocity explodes linearly by k = 5
    assert math.isclose(raw_count_velocity(t_prev, t_curr_scaled), 7.5, rel_tol=1e-12)


def test_openfda_parsers_and_sips_audit_pipeline():
    assert date_to_quarter("20071114") == "2007Q4"
    assert date_to_quarter("19990101") is None
    assert quarter_diff("2007Q4", "2005Q1") == 11

    agg = aggregate_daily_to_quarterly([{"time": "20190710", "count": 5}, {"time": "20190815", "count": 7}])
    assert agg == {"2019Q3": 12}

    c1, c2 = parse_enforcement_recalls(
        {
            "results": [
                {"event_id": "E1", "classification": "Class I", "recall_initiation_date": "20180713"},
                {"event_id": "E1", "classification": "Class I", "recall_initiation_date": "20180713"},
                {"event_id": "E2", "classification": "Class II", "recall_initiation_date": "20200101"},
            ]
        },
        max_date_yyyymmdd="20181231",
    )
    assert (c1, c2) == (1, 0)
    assert parse_label_boxed_warning({"results": [{"boxed_warning": ["WARNING: CARDIOVASCULAR RISK"]}]}) is True
    assert parse_label_boxed_warning({"results": [{}]}) is False

    n_ct, _ = parse_ct_safety_terminations(
        {
            "studies": [
                {"protocolSection": {"identificationModule": {"nctId": "NCT1"}, "statusModule": {"whyStopped": "safety issues (toxicity)"}}},
                {"protocolSection": {"identificationModule": {"nctId": "NCT2"}, "statusModule": {"whyStopped": "low recruitment; no safety concerns"}}},
            ]
        }
    )
    assert n_ct == 1

    # End-to-end single-pillar Class I recall audit -> SIPS_infty RED while L1 misses
    calm_quarters = [QuarterlyObservation(f"2017Q{i+1}", a=2, b=500, c=400, d=99600) for i in range(4)]
    eproc = SequentialEProcess(gamma=1.5, alpha=0.05).run(calm_quarters)
    rep = compute_safety_audit("VALSARTAN", "BLADDER CANCER", calm_quarters, eproc, class1_recalls=2)
    assert rep.regime == "RED"
    assert rep.dominant_pillar == "regulatory_trial_concordance"
    assert rep.sips_score_0_100 >= 80.0
    assert rep.lp1_score_0_100 < 40.0


def test_input_validation_guards():
    with pytest.raises(ValueError):
        ContingencyTable(0, 10, 10, 10)
    with pytest.raises(ValueError):
        gamma_null_prob(0.5, 0.1)
    with pytest.raises(ValueError):
        gamma_null_prob(1.5, 0.0)
    t = ContingencyTable(10, 100, 20, 1000)
    assert wilson_upper_bound(10, 1000) > 0.01
    assert prr_chi2(t) > 0.0
    assert ror_ci_95(t)[0] < ror(t) < ror_ci_95(t)[1]
    assert math.isfinite(bcpnn_ic025(t))


def test_edge_cohort_bundle_parity_and_cli_help():
    import json
    import subprocess
    import sys
    from pathlib import Path
    from fdaradar import full_manski_analysis

    root = Path(__file__).resolve().parent.parent
    bundle_path = root / "data" / "cohort_edge_bundle.json"
    assert bundle_path.exists()
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    assert len(bundle["cohort"]) == 20
    assert len(bundle["global_all_quarters"]) >= 85

    # Verify full_manski_analysis top-level export & Unity Breakdown Identity
    t = ContingencyTable(45, 500, 120, 99880)
    m = full_manski_analysis(t, gamma1=1.5, gamma0=1.0, tau=2.0)
    assert math.isclose(m.gamma_star_prr_unity, m.ror_obs, rel_tol=1e-12)
    assert m.prr_low < m.prr_obs < m.prr_high
    assert m.ror_low < m.ror_obs < m.ror_high

    # Verify CLI entrypoint responds cleanly to --help
    proc = subprocess.run(
        [sys.executable, "-m", "fdaradar.cli", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "FDARadar" in proc.stdout
    assert "audit" in proc.stdout
    assert "verify-lean" in proc.stdout

