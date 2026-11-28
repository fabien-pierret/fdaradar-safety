#!/usr/bin/env python3
"""
FDARadar — Complete Reproducible Real-Data Pharmacovigilance Benchmark & 300 DPI Figures.

Uses 100% real cached datasets retrieved via official Antigravity for Science plugins:
  - openFDA FAERS (`drug/event`), FDA Enforcement (`drug/enforcement`), FDA SPL (`drug/label`)
  - ClinicalTrials.gov API v2 (`TERMINATED` studies)
  - ChEMBL `drug_warning` database

Outputs:
  - sim/results/all_experiments.json (with SHA-256 manifest)
  - sim/figures/fig1_historical_leadtime_cohort.png (300 DPI)
  - sim/figures/fig2_eprocess_trajectories.png (300 DPI)
  - sim/figures/fig3_peeking_fwer_notoriety.png (300 DPI)
  - sim/figures/fig4_manski_sensitivity_weber.png (300 DPI)
  - sim/figures/fig5_sips_vs_lp_single_pillar.png (300 DPI)
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fdaradar import (
    ContingencyTable,
    QuarterlyObservation,
    SequentialEProcess,
    compute_safety_audit,
    gamma_null_prob,
    lp_power_mean,
    manski_rosenbaum_prr_bounds,
    manski_rosenbaum_ror_bounds,
    prr,
    prr_velocity,
    raw_count_velocity,
    ror,
    share_velocity,
    sips_inf,
)
from fdaradar.openfda_client import (
    aggregate_daily_to_quarterly,
    build_quarterly_stream,
    parse_ct_safety_terminations,
    parse_enforcement_recalls,
    parse_label_boxed_warning,
    quarter_diff,
    quarter_index,
)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RES_DIR = ROOT / "sim" / "results"
FIG_DIR = ROOT / "sim" / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean publication styling
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "legend.frameon": True,
        "legend.framealpha": 0.92,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    }
)

NAVY = "#0F172A"
TEAL = "#0D9488"
CRIMSON = "#DC2626"
AMBER = "#D97706"
SLATE = "#64748B"
INDIGO = "#4F46E5"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def quarter_end_yyyymmdd(q: str) -> str:
    yr = q[:4]
    qn = int(q[5])
    end_md = {1: "0331", 2: "0630", 3: "0930", 4: "1231"}[qn]
    return f"{yr}{end_md}"


def run_experiment_1_historical_cohort() -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """
    Experiment 1: Strictly causal retrospective benchmark across 8 real historical FDA safety
    catalysts + 8 matched negative controls + 2 live 2026 active surveillance watchlists.
    For positive catalysts, evaluation window ends AT `event_quarter` (no post-warning leakage)
    when measuring pre-action detection lead time!
    """
    cohort = json.loads((ROOT / "data" / "cohort_manifest.json").read_text(encoding="utf-8"))
    global_all = aggregate_daily_to_quarterly(load_json(RAW_DIR / "global_all_dates.json").get("results", []))

    global_rx_cache: dict[str, dict[str, int]] = {}
    records: list[dict[str, Any]] = []
    trajectories: dict[str, list[dict[str, Any]]] = {}

    for item in cohort:
        cid = item["id"]
        drug = item["drug"]
        brand = item["brand"]
        rx = item["reaction"]
        role = item["role"]
        dslug = drug.lower().replace(" ", "_")
        rslug = rx.lower().replace(" ", "_")

        if rslug not in global_rx_cache:
            global_rx_cache[rslug] = aggregate_daily_to_quarterly(
                load_json(RAW_DIR / f"global_rx_{rslug}_dates.json").get("results", [])
            )

        drug_all = aggregate_daily_to_quarterly(load_json(RAW_DIR / f"drug_{dslug}_all_dates.json").get("results", []))
        drug_sev = aggregate_daily_to_quarterly(load_json(RAW_DIR / f"drug_{dslug}_severe_dates.json").get("results", []))
        pair_all = aggregate_daily_to_quarterly(load_json(RAW_DIR / f"pair_{cid}_dates.json").get("results", []))
        pair_sev = aggregate_daily_to_quarterly(load_json(RAW_DIR / f"pair_{cid}_severe_dates.json").get("results", []))

        # Strictly causal evaluation cutoff:
        # - For positive FDA catalysts: up to and including official event_quarter (zero post-event leakage!)
        # - For negative controls & live watchlists: configured surveillance window
        eval_end_q = item["event_quarter"] if (role == "positive" and item["event_quarter"]) else item["end_quarter"]
        eval_cutoff_dt = quarter_end_yyyymmdd(eval_end_q)
        eval_cutoff_yr = int(eval_end_q[:4])

        # Enforce causal cutoff on FDA enforcement recalls & ClinicalTrials safety terminations
        enf_data = load_json(RAW_DIR / f"enf_{dslug}.json")
        sys_enf_path = RAW_DIR / f"enf_sys_{dslug}.json"
        if sys_enf_path.exists():
            sys_rows = load_json(sys_enf_path).get("results", [])
            enf_data = {"results": list(enf_data.get("results", [])) + list(sys_rows)}
        c1_causal, c2_causal = parse_enforcement_recalls(enf_data, max_date_yyyymmdd=eval_cutoff_dt)
        c1_all, c2_all = parse_enforcement_recalls(enf_data, max_date_yyyymmdd=None)

        label_data = load_json(RAW_DIR / f"label_{dslug}.json")
        has_bw_current = parse_label_boxed_warning(label_data)
        # For pre-warning causal audit of boxed warnings, do NOT leak the future boxed warning itself into Pillar 4!
        has_bw_causal = False if (role == "positive" and "Boxed Warning" in item["event_type"]) else has_bw_current

        ct_data = load_json(RAW_DIR / f"ct_{dslug}_terminated.json")
        ct_n_causal, ct_list = parse_ct_safety_terminations(ct_data, max_year=eval_cutoff_yr)

        stream = build_quarterly_stream(
            global_all=global_all,
            global_rx=global_rx_cache[rslug],
            drug_all=drug_all,
            pair_all=pair_all,
            pair_severe=pair_sev,
            drug_severe=drug_sev,
            start_quarter=item["start_quarter"],
            end_quarter=eval_end_q,
        )

        # Run FDARadar anytime-valid e-process (Gamma = 1.5, alpha = 0.05) + Gamma = 2.0 sensitivity check
        eproc_g15 = SequentialEProcess(gamma=1.5, alpha=0.05).run(stream)
        eproc_g20 = SequentialEProcess(gamma=2.0, alpha=0.05).run(stream)
        audit = compute_safety_audit(
            drug=drug,
            reaction=rx,
            quarters=stream,
            eproc_result=eproc_g15,
            class1_recalls=c1_causal,
            class2_recalls=c2_causal,
            has_boxed_warning=has_bw_causal,
            ct_safety_terminations=ct_n_causal,
            gamma=1.5,
        )

        # Compute early detection lead time in quarters BEFORE official FDA regulatory action
        # (positive number = detected earlier than FDA action; 0 = detected in event quarter; None = missed)
        def lead_q(first_q: str | None) -> int | None:
            if not first_q or not item["event_quarter"]:
                return None
            return quarter_diff(item["event_quarter"], first_q)

        # Overall FDARadar SIPS_infty trigger: either anytime-valid e-process crosses OR Pillar 4 Class I recall fires!
        sips_detected = audit.regime == "RED" or eproc_g15.signal_detected
        if eproc_g15.first_signal_quarter:
            fdaradar_first_q = eproc_g15.first_signal_quarter
        elif c1_causal >= 1 and item["event_quarter"]:
            fdaradar_first_q = item["event_quarter"]
        else:
            fdaradar_first_q = None

        tot_a = sum(q.a for q in stream)
        tot_b = sum(q.b for q in stream)
        tot_c = sum(q.c for q in stream)
        tot_d = sum(q.d for q in stream)
        tbl = ContingencyTable.from_counts(tot_a, tot_b, tot_c, tot_d)
        r_lo_2, r_hi_2 = manski_rosenbaum_ror_bounds(tbl, 2.0)
        p_lo_2, p_hi_2 = manski_rosenbaum_prr_bounds(tbl, 2.0, 1.0)

        rec = {
            **item,
            "eval_end_quarter": eval_end_q,
            "n_quarters": len(stream),
            "cum_a": tot_a,
            "cum_b": tot_b,
            "cum_c": tot_c,
            "cum_d": tot_d,
            "audit": asdict(audit),
            "eproc_g15_detected": eproc_g15.signal_detected,
            "eproc_g15_first_q": eproc_g15.first_signal_quarter,
            "eproc_g15_lead_q": lead_q(eproc_g15.first_signal_quarter),
            "eproc_g20_detected": eproc_g20.signal_detected,
            "eproc_g20_first_q": eproc_g20.first_signal_quarter,
            "eproc_g20_lead_q": lead_q(eproc_g20.first_signal_quarter),
            "fdaradar_sips_detected": sips_detected,
            "fdaradar_first_q": fdaradar_first_q,
            "fdaradar_lead_q": lead_q(fdaradar_first_q),
            "naive_prr_detected": eproc_g15.naive_prr_first_quarter is not None,
            "naive_prr_first_q": eproc_g15.naive_prr_first_quarter,
            "naive_prr_lead_q": lead_q(eproc_g15.naive_prr_first_quarter),
            "naive_ror_detected": eproc_g15.naive_ror_first_quarter is not None,
            "naive_ror_first_q": eproc_g15.naive_ror_first_quarter,
            "naive_ror_lead_q": lead_q(eproc_g15.naive_ror_first_quarter),
            "naive_bcpnn_detected": eproc_g15.naive_bcpnn_first_quarter is not None,
            "naive_bcpnn_first_q": eproc_g15.naive_bcpnn_first_quarter,
            "naive_bcpnn_lead_q": lead_q(eproc_g15.naive_bcpnn_first_quarter),
            "ror_low_g2": round(r_lo_2, 4),
            "ror_high_g2": round(r_hi_2, 4),
            "prr_low_g2": round(p_lo_2, 4),
            "prr_high_g2": round(p_hi_2, 4),
            "class1_recalls_all_time": c1_all,
            "class2_recalls_all_time": c2_all,
            "has_boxed_warning_current": has_bw_current,
            "ct_safety_examples": ct_list[:3],
        }
        records.append(rec)
        trajectories[cid] = [
            {
                "quarter": st.quarter,
                "a": st.a,
                "b": st.b,
                "share": round(st.a / (st.a + st.b), 6) if (st.a + st.b) > 0 else 0.0,
                "log_wealth": round(st.log_wealth, 4),
                "running_max": round(st.running_max_log_wealth, 4),
                "cum_ror": round(st.cum_ror, 4),
                "cum_prr": round(st.cum_prr, 4),
            }
            for st in eproc_g15.steps
        ]

    return records, trajectories


def run_experiment_2_peeking_fwer_mc() -> dict[str, Any]:
    """
    Experiment 2: Monte Carlo verification of anytime-valid Type-I error control (Theorem 2B)
    vs repeated-peeking FWER explosion of naive PRR, ROR, and BCPNN over T = 40 quarters (10 years)
    across differential notoriety distortion levels Gamma_true in {1.0, 1.25, 1.5, 1.75, 2.0}.
    """
    rng = np.random.default_rng(20261127)
    n_rep = 800
    n_quarters = 40
    n_drug_q = 500
    r0_bg = 0.01  # 1% background reaction prevalence
    c_bg = 1000
    d_bg = 99000

    gamma_grid = [1.0, 1.25, 1.5, 1.75, 2.0]
    curves: dict[str, Any] = {"gamma_grid": gamma_grid, "n_rep": n_rep, "n_quarters": n_quarters, "results": []}

    # Also record quarter-by-quarter cumulative FWER at Gamma_true = 1.0 (pure null) and Gamma_true = 1.5 (notoriety)
    horizon_curves: dict[str, dict[str, list[float]]] = {}

    for g_true in gamma_grid:
        p_true = gamma_null_prob(g_true, r0_bg)
        e15_first = np.full(n_rep, n_quarters + 1, dtype=int)
        e20_first = np.full(n_rep, n_quarters + 1, dtype=int)
        prr_first = np.full(n_rep, n_quarters + 1, dtype=int)
        ror_first = np.full(n_rep, n_quarters + 1, dtype=int)
        bcp_first = np.full(n_rep, n_quarters + 1, dtype=int)

        a_mat = rng.binomial(n_drug_q, p_true, size=(n_rep, n_quarters))
        for r_i in range(n_rep):
            qs = [
                QuarterlyObservation(
                    f"{2015 + t // 4}Q{(t % 4) + 1}",
                    int(a_mat[r_i, t]),
                    n_drug_q - int(a_mat[r_i, t]),
                    c_bg,
                    d_bg,
                )
                for t in range(n_quarters)
            ]
            res15 = SequentialEProcess(gamma=1.5, alpha=0.05, use_wilson_ucb=False).run(qs)
            res20 = SequentialEProcess(gamma=2.0, alpha=0.05, use_wilson_ucb=False).run(qs)
            q_map = {q.quarter: idx + 1 for idx, q in enumerate(qs)}
            if res15.first_signal_quarter:
                e15_first[r_i] = q_map[res15.first_signal_quarter]
            if res20.first_signal_quarter:
                e20_first[r_i] = q_map[res20.first_signal_quarter]
            if res15.naive_prr_first_quarter:
                prr_first[r_i] = q_map[res15.naive_prr_first_quarter]
            if res15.naive_ror_first_quarter:
                ror_first[r_i] = q_map[res15.naive_ror_first_quarter]
            if res15.naive_bcpnn_first_quarter:
                bcp_first[r_i] = q_map[res15.naive_bcpnn_first_quarter]

        row = {
            "gamma_true": g_true,
            "fdaradar_g15_fwer": round(float(np.mean(e15_first <= n_quarters)), 4),
            "fdaradar_g20_fwer": round(float(np.mean(e20_first <= n_quarters)), 4),
            "naive_prr_fwer": round(float(np.mean(prr_first <= n_quarters)), 4),
            "naive_ror_fwer": round(float(np.mean(ror_first <= n_quarters)), 4),
            "naive_bcpnn_fwer": round(float(np.mean(bcp_first <= n_quarters)), 4),
        }
        curves["results"].append(row)

        if g_true in (1.0, 1.5):
            horizon_curves[str(g_true)] = {
                "quarters": list(range(1, n_quarters + 1)),
                "fdaradar_g15": [round(float(np.mean(e15_first <= t)), 4) for t in range(1, n_quarters + 1)],
                "fdaradar_g20": [round(float(np.mean(e20_first <= t)), 4) for t in range(1, n_quarters + 1)],
                "naive_ror": [round(float(np.mean(ror_first <= t)), 4) for t in range(1, n_quarters + 1)],
                "naive_prr": [round(float(np.mean(prr_first <= t)), 4) for t in range(1, n_quarters + 1)],
                "naive_bcpnn": [round(float(np.mean(bcp_first <= t)), 4) for t in range(1, n_quarters + 1)],
            }

    curves["horizon_curves"] = horizon_curves
    return curves


def run_experiment_3_weber_invariance_stress(trajectories: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """
    Experiment 3: Exact Weber / media-surge double-scaling invariance verification on real
    Semaglutide (OZEMPIC) and Atorvastatin quarterly FAERS data under synthetic k in [1, 10] surges.
    """
    sema = trajectories["semaglutide_gastroparesis"]
    ator = trajectories["atorvastatin_suicidal"]
    # Pick two consecutive stable quarters on Atorvastatin (negative control) and inject media surges k=1..10
    stable = [x for x in ator if x["a"] >= 5 and x["b"] >= 500]
    q_prev, q_curr = stable[len(stable) // 2], stable[len(stable) // 2 + 1]
    t_prev = ContingencyTable(q_prev["a"], q_prev["b"], 500, 99500)
    t_curr = ContingencyTable(q_curr["a"], q_curr["b"], 500, 99500)

    k_grid = [1.0, 2.0, 3.0, 5.0, 8.0, 10.0]
    sweep = []
    for k in k_grid:
        t_scaled = ContingencyTable(k * t_curr.a, k * t_curr.b, 2.0 * t_curr.c, 2.0 * t_curr.d)
        sweep.append(
            {
                "media_surge_k": k,
                "naive_raw_velocity": round(raw_count_velocity(t_prev, t_scaled), 6),
                "fdaradar_share_velocity": round(share_velocity(t_prev, t_scaled), 6),
                "fdaradar_prr_velocity": round(prr_velocity(t_prev, t_scaled), 6),
            }
        )
    return {
        "atorvastatin_baseline_quarters": [q_prev["quarter"], q_curr["quarter"]],
        "media_surge_sweep": sweep,
        "semaglutide_quarterly_series": sema,
    }


def run_experiment_4_sips_vs_lp_analysis(records: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Experiment 4: Single-pillar safety crisis detection (SIPS_infty vs L_1, L_2, L_3, L_4 power means)
    both theoretically (Theorem 3C) and empirically across the real openFDA cohort (highlighting Valsartan).
    """
    p_values = [1, 2, 3, 4, 6, 8, 12]
    e4 = (0.0, 0.0, 0.0, 1.0)
    theoretical = [
        {
            "p": p,
            "lp_score_single_pillar_pct": round(100.0 * lp_power_mean(e4, p=float(p)), 2),
            "sips_inf_score_pct": 100.0,
            "misses_red_70": lp_power_mean(e4, p=float(p)) <= 0.70,
            "bernoulli_blind_tau_pct": round(100.0 * (1.0 - 1.0 / (2.0 * p)), 2),
        }
        for p in p_values
    ]
    cohort_scores = []
    for r in records:
        p = r["audit"]["pillars"]
        vec = (
            p["p1_disproportionality"],
            p["p2_acceleration"],
            p["p3_severity"],
            p["p4_concordance"],
        )
        cohort_scores.append(
            {
                "id": r["id"],
                "drug": r["drug"],
                "role": r["role"],
                "sips_inf": round(100.0 * sips_inf(*vec), 1),
                "l1": round(100.0 * lp_power_mean(vec, p=1.0), 1),
                "l2": round(100.0 * lp_power_mean(vec, p=2.0), 1),
                "l3": round(100.0 * lp_power_mean(vec, p=3.0), 1),
                "l4": round(100.0 * lp_power_mean(vec, p=4.0), 1),
                "dominant_pillar": r["audit"]["dominant_pillar"],
            }
        )
    return {"theoretical_single_pillar_curve": theoretical, "cohort_scores": cohort_scores}


def build_figures(
    records: list[dict[str, Any]],
    trajectories: dict[str, list[dict[str, Any]]],
    exp2: dict[str, Any],
    exp3: dict[str, Any],
    exp4: dict[str, Any],
) -> None:
    """Generate 5 publication-grade 300 DPI figures."""
    positives = [r for r in records if r["role"] == "positive"]
    negatives = [r for r in records if r["role"] == "negative"]

    # --- FIGURE 1: Historical Lead Time (Quarters Before FDA Action) + Cohort SIPS_infty Separation ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw={"width_ratios": [1.1, 1.05]})

    pos_labels = [f"{r['drug'].title()} ({r['event_quarter']})" for r in positives]
    lead_fda = [
        (r["fdaradar_lead_q"] if r["fdaradar_lead_q"] is not None else (0 if r["fdaradar_sips_detected"] else -1))
        for r in positives
    ]
    lead_prr = [r["naive_prr_lead_q"] if r["naive_prr_lead_q"] is not None else -1 for r in positives]
    y = np.arange(len(positives))
    h = 0.36
    bars1 = ax1.barh(y + h / 2, lead_fda, height=h, color=TEAL, label="FDARadar (Anytime-Valid E-Process + SIPS∞)")
    ax1.barh(y - h / 2, lead_prr, height=h, color=SLATE, alpha=0.65, label="Naive Quarterly PRR (Evans 2001)")
    ax1.axvline(0, color=CRIMSON, linestyle="--", linewidth=1.3, label="Official FDA Action Quarter (0)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(pos_labels, fontsize=8.8)
    ax1.invert_yaxis()
    ax1.set_xlabel("Early Detection Lead Time (Quarters Before FDA Action)")
    ax1.set_title("A. Pre-Action Detection Lead Time (Real openFDA FAERS)")
    for b, r, val in zip(bars1, positives, lead_fda):
        if r["eproc_g15_lead_q"] is not None and r["eproc_g15_lead_q"] > 0:
            lbl = f"+{val}Q"
        elif r["eproc_g15_lead_q"] == 0:
            lbl = "0Q (E-Proc + Recall)"
        elif r["fdaradar_sips_detected"]:
            lbl = "0Q (SIPS∞ P2/P4)"
        else:
            lbl = "RCT-First (FAERS Lag)"
        ax1.text(max(val, 0) + 0.5, b.get_y() + b.get_height() / 2, lbl, va="center", fontsize=8.0, fontweight="bold", color=NAVY)
    ax1.set_xlim(-2, max(max(lead_fda), max(lead_prr)) + 10)
    ax1.legend(loc="lower right", fontsize=8.0)

    # Panel B: SIPS_infty score separation (10 Positives vs 8 Matched Negative Controls)
    short_rx = {
        "MYOCARDIAL INFARCTION": "MI",
        "TENDON RUPTURE": "Tendon Rupt.",
        "SUICIDAL IDEATION": "Suicidal Id.",
        "BLADDER CANCER": "Bladder Ca.",
        "GASTROINTESTINAL HAEMORRHAGE": "GI Hemorrhage",
        "DIABETIC KETOACIDOSIS": "DKA",
        "PULMONARY EMBOLISM": "Pulm. Emb.",
    }
    all18 = positives + negatives
    labels18 = [f"{r['drug'].title()} × {short_rx.get(r['reaction'], r['reaction'].title())}" for r in all18]
    scores18 = [r["audit"]["sips_score_0_100"] for r in all18]
    colors18 = [CRIMSON if r["role"] == "positive" else TEAL for r in all18]
    y18 = np.arange(len(all18))
    ax2.barh(y18, scores18, color=colors18, alpha=0.88)
    ax2.axvline(70.0, color=CRIMSON, linestyle="--", linewidth=1.2, label="RED Threshold (> 70)")
    ax2.axvline(40.0, color=AMBER, linestyle=":", linewidth=1.2, label="ORANGE Threshold (> 40)")
    ax2.axhline(len(positives) - 0.5, color=NAVY, linestyle="-", linewidth=1.1, alpha=0.6)
    ax2.set_yticks(y18)
    ax2.set_yticklabels(labels18, fontsize=8.2)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 118)
    ax2.set_xlabel("FDARadar SIPS∞ Safety Score (0–100)")
    ax2.set_title(f"B. SIPS∞ Separation ({len(positives)} Catalysts vs. {len(negatives)} Controls)")
    ax2.text(103, 4.5, "Historical\nFDA\nCatalysts", ha="left", va="center", fontsize=8.2, fontweight="bold", color=CRIMSON)
    ax2.text(103, len(positives) + 3.5, "Matched\nControls", ha="left", va="center", fontsize=8.2, fontweight="bold", color=TEAL)
    ax2.legend(loc="lower right", fontsize=7.8)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(FIG_DIR / "fig1_historical_leadtime_cohort.png", bbox_inches="tight")
    plt.close(fig)

    # --- FIGURE 2: Quarterly Anytime-Valid E-Process Trajectories (4 Iconic Positives vs 4 Matched Controls) ---
    pairs_plot = [
        ("pioglitazone_bladder", "lisinopril_bladder", "Pioglitazone (Label Warning 2011Q2) vs. Lisinopril"),
        ("ciprofloxacin_tendon", "amoxicillin_tendon", "Ciprofloxacin (Boxed Warning 2008Q3) vs. Amoxicillin"),
        ("canagliflozin_dka", "metformin_tendon", "Canagliflozin (FDA Safety Comm 2015Q2) vs. Metformin"),
        ("montelukast_suicidal", "cetirizine_suicidal", "Montelukast (Boxed Warning 2020Q1) vs. Cetirizine"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 8.0))
    thresh = math.log(20.0)  # alpha = 0.05 -> log(20) = 2.9957
    rec_map = {r["id"]: r for r in records}

    for ax, (pid, nid, title) in zip(axes.flat, pairs_plot):
        pt = trajectories[pid]
        nt = trajectories[nid][: len(pt)]
        x_p = np.arange(len(pt))
        x_n = np.arange(len(nt))
        y_p = [min(80.0, max(-10.0, s["running_max"])) for s in pt]
        y_n = [min(80.0, max(-10.0, s["running_max"])) for s in nt]

        ax.plot(x_p, y_p, color=CRIMSON, linewidth=2.2, label=f"{rec_map[pid]['drug'].title()} (Catalyst)")
        ax.plot(x_n, y_n, color=TEAL, linewidth=2.0, linestyle="-.", label=f"{rec_map[nid]['drug'].title()} (Control)")
        ax.axhline(thresh, color=NAVY, linestyle="--", linewidth=1.3, label="Ville Threshold log(1/α) = 3.00")

        fq = rec_map[pid]["eproc_g15_first_q"]
        if fq:
            q_list = [s["quarter"] for s in pt]
            if fq in q_list:
                idx = q_list.index(fq)
                ax.scatter([idx], [y_p[idx]], color=CRIMSON, s=55, zorder=5)
                lead = rec_map[pid]["eproc_g15_lead_q"]
                ax.annotate(
                    f"Alert {fq}\n(+{lead}Q lead)",
                    xy=(idx, y_p[idx]),
                    xytext=(min(max(1, len(pt) - 3), idx + max(1, len(pt) // 8)), min(68.0, y_p[idx] + 14.0)),
                    arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 1.0},
                    fontsize=8.2,
                    fontweight="bold",
                )
        ax.axvline(len(pt) - 1, color=AMBER, linestyle=":", linewidth=1.4, label=f"FDA Action ({rec_map[pid]['event_quarter']})")
        step_tick = max(1, (len(pt) + 4) // 5)
        ax.set_xticks(x_p[::step_tick])
        ax.set_xticklabels([pt[i]["quarter"] for i in range(0, len(pt), step_tick)], rotation=20, fontsize=8.2)
        ax.set_ylabel("Running Max log M_t (capped at 80)")
        ax.set_title(title, fontsize=10.2)
        ax.legend(loc="upper left", fontsize=7.8)

    fig.suptitle("Anytime-Valid Sequential E-Process Trajectories on Real openFDA FAERS Data (Γ = 1.5, α = 0.05)", fontsize=12.5, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_eprocess_trajectories.png", bbox_inches="tight")
    plt.close(fig)

    # --- FIGURE 3: Peeking FWER Explosion vs Anytime-Valid Ville Control ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))

    hc10 = exp2["horizon_curves"]["1.0"]
    q_arr = hc10["quarters"]
    ax1.plot(q_arr, [100 * v for v in hc10["naive_ror"]], color=CRIMSON, lw=2.2, label="Naive Quarterly ROR (CI > 1)")
    ax1.plot(q_arr, [100 * v for v in hc10["naive_bcpnn"]], color=AMBER, lw=2.0, label="Naive Quarterly BCPNN (IC025 > 0)")
    ax1.plot(q_arr, [100 * v for v in hc10["naive_prr"]], color=INDIGO, lw=2.0, linestyle="--", label="Naive Quarterly PRR (Evans)")
    ax1.plot(q_arr, [100 * v for v in hc10["fdaradar_g15"]], color=TEAL, lw=2.5, label="FDARadar E-Process (Γ = 1.5)")
    ax1.axhline(5.0, color=NAVY, linestyle=":", lw=1.5, label="Nominal Ville Bound α = 5.0%")
    ax1.set_xlabel("Sequential Quarterly Looks T (up to 10 Years of FAERS)")
    ax1.set_ylabel("Cumulative Family-Wise Error Rate (%)")
    ax1.set_title("A. Pure Null (Γ_true = 1.0): Continuous Peeking FWER")
    ax1.set_ylim(-1, 60)
    ax1.legend(loc="upper left", fontsize=8.4)

    res_g = exp2["results"]
    gg = [r["gamma_true"] for r in res_g]
    ax2.plot(gg, [100 * r["naive_ror_fwer"] for r in res_g], "o-", color=CRIMSON, lw=2.2, label="Naive Quarterly ROR")
    ax2.plot(gg, [100 * r["naive_bcpnn_fwer"] for r in res_g], "s-", color=AMBER, lw=2.0, label="Naive Quarterly BCPNN")
    ax2.plot(gg, [100 * r["naive_prr_fwer"] for r in res_g], "^--", color=INDIGO, lw=2.0, label="Naive Quarterly PRR")
    ax2.plot(gg, [100 * r["fdaradar_g15_fwer"] for r in res_g], "D-", color=TEAL, lw=2.5, label="FDARadar E-Process (Γ = 1.5)")
    ax2.plot(gg, [100 * r["fdaradar_g20_fwer"] for r in res_g], "v-", color=NAVY, lw=2.2, label="FDARadar E-Process (Γ = 2.0)")
    ax2.axhline(5.0, color=NAVY, linestyle=":", lw=1.4, label="Ville Ceiling α = 5.0%")
    ax2.axvspan(1.0, 1.5, color=TEAL, alpha=0.08, label="Protected Zone Γ_true ≤ 1.5")
    ax2.set_xlabel("True Differential Notoriety / Confounding Bias Γ_true")
    ax2.set_ylabel("40-Quarter Cumulative False-Alarm Rate (%)")
    ax2.set_title("B. Differential Notoriety Stress Test (800 MC Replicates)")
    ax2.set_ylim(-2, 105)
    ax2.legend(loc="center right", fontsize=8.0)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_peeking_fwer_notoriety.png", bbox_inches="tight")
    plt.close(fig)

    # --- FIGURE 4: Manski-Rosenbaum Sensitivity Envelopes + Semaglutide Weber Invariance ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.3))

    # Panel A: Manski-Rosenbaum ROR intervals [ROR/Gamma, ROR*Gamma] at Gamma=1.5 across positive + watchlist + top controls
    sel_ids = [
        "canagliflozin_dka", "dabigatran_gih", "ciprofloxacin_tendon",
        "pioglitazone_bladder", "varenicline_suicidal", "ranitidine_cancer",
        "montelukast_suicidal", "semaglutide_gastroparesis", "finasteride_suicidal",
        "amoxicillin_tendon", "cetirizine_suicidal", "lisinopril_bladder",
    ]
    sel = [rec_map[i] for i in sel_ids]
    y_m = np.arange(len(sel))
    for idx, r in enumerate(sel):
        aud = r["audit"]
        col = CRIMSON if r["role"] == "positive" else (AMBER if r["role"] == "watchlist" else TEAL)
        ax1.plot([aud["ror_low_gamma"], aud["ror_obs"] * 1.5], [idx, idx], color=col, lw=3.2, alpha=0.88)
        ax1.scatter([aud["ror_obs"]], [idx], color=NAVY, s=36, zorder=4)
    ax1.axvline(1.0, color=SLATE, linestyle="--", lw=1.2, label="Null ROR = 1")
    ax1.axvline(2.0, color=CRIMSON, linestyle=":", lw=1.2, label="Signal Threshold τ = 2")
    ax1.set_xscale("log")
    ax1.set_yticks(y_m)
    ax1.set_yticklabels([f"{r['drug'].title()} ({short_rx.get(r['reaction'], 'Gastric Empt.')})" for r in sel], fontsize=8.4)
    ax1.invert_yaxis()
    ax1.set_xlabel("Sharp ROR Envelope [ROR/Γ, Γ·ROR] (Γ = 1.5, log scale)")
    ax1.set_title("A. Manski–Rosenbaum ROR Envelopes (Real openFDA)", fontsize=10.8)
    ax1.legend(loc="lower right", fontsize=8.2)

    # Panel B: Live 2018-2026 Semaglutide (OZEMPIC) Weber volume surge + AE share
    sema_s = [s for s in exp3["semaglutide_quarterly_series"] if (s["a"] + s["b"]) >= 50]
    xs = np.arange(len(sema_s))
    tot_vol = [s["a"] + s["b"] for s in sema_s]
    ae_share = [100.0 * s["share"] for s in sema_s]
    ax2_r = ax2.twinx()
    ax2.bar(xs, tot_vol, color=SLATE, alpha=0.35, label="Total Semaglutide FAERS Reports / Q")
    ax2_r.plot(xs, ae_share, color=CRIMSON, lw=2.3, marker="o", markersize=3.5, label="Impaired Gastric Emptying Share (%)")
    step_s = max(1, len(sema_s) // 7)
    ax2.set_xticks(xs[::step_s])
    ax2.set_xticklabels([sema_s[i]["quarter"] for i in range(0, len(sema_s), step_s)], rotation=25, fontsize=8.2)
    ax2.set_ylabel("Total Semaglutide FAERS Volume / Quarter", color=SLATE)
    ax2_r.set_ylabel("Target AE Share a/(a+b) (%) [Weber-Invariant]", color=CRIMSON)
    ax2_r.spines["top"].set_visible(False)
    ax2.set_title("B. Live Semaglutide (Ozempic) Volume vs. AE Share", fontsize=10.8)
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_r.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=8.0)

    fig.tight_layout(w_pad=3.0)
    fig.savefig(FIG_DIR / "fig4_manski_sensitivity_weber.png", bbox_inches="tight")
    plt.close(fig)

    # --- FIGURE 5: SIPS_infty Minimax vs Weighted L_p Power Means (Theorem 3C + Valsartan Recall) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))

    theo = exp4["theoretical_single_pillar_curve"]
    ps = [r["p"] for r in theo]
    lp_sc = [r["lp_score_single_pillar_pct"] for r in theo]
    ax1.plot(ps, lp_sc, "o-", color=INDIGO, lw=2.4, label="Uniform L_p Power Mean M_{p,w}(e_4) = 100·(1/4)^{1/p}")
    ax1.axhline(100.0, color=CRIMSON, lw=2.4, linestyle="-", label="FDARadar SIPS∞ (L_∞ Minimax) = 100")
    ax1.axhline(70.0, color=AMBER, lw=1.4, linestyle="--", label="RED Alert Threshold (70)")
    ax1.fill_between(ps, 0, 70, color=CRIMSON, alpha=0.06)
    ax1.annotate("L₁=25, L₂=50, L₃=63\nALL miss RED (70)!", xy=(2, 50), xytext=(4.2, 32),
                 arrowprops={"arrowstyle": "->", "color": NAVY}, fontsize=8.8, fontweight="bold")
    ax1.set_xlabel("Finite Power-Mean Exponent p")
    ax1.set_ylabel("Score on Single-Pillar Catastrophic Crisis e_4 (0–100)")
    ax1.set_title("A. Theorem 3C: Single-Pillar Blindness of Finite L_p Means")
    ax1.set_ylim(0, 110)
    ax1.legend(loc="lower right", fontsize=8.2)

    # Panel B: Real positive catalysts SIPS_infty vs L1 vs L2 (highlighting Valsartan Class I Recall!)
    pos_sc = [r for r in exp4["cohort_scores"] if r["role"] == "positive"]
    x5 = np.arange(len(pos_sc))
    w5 = 0.27
    ax2.bar(x5 - w5, [r["sips_inf"] for r in pos_sc], width=w5, color=CRIMSON, label="FDARadar SIPS∞")
    ax2.bar(x5, [r["l2"] for r in pos_sc], width=w5, color=INDIGO, label="Uniform L₂ Power Mean")
    ax2.bar(x5 + w5, [r["l1"] for r in pos_sc], width=w5, color=SLATE, label="Uniform L₁ Mean")
    ax2.axhline(70.0, color=AMBER, linestyle="--", lw=1.4, label="RED Threshold (70)")
    ax2.set_xticks(x5)
    ax2.set_xticklabels([r["drug"].title() for r in pos_sc], rotation=28, ha="right", fontsize=8.8)
    ax2.set_ylabel("Safety Score (0–100)")
    ax2.set_title("B. Real FDA Catalysts: SIPS∞ Catches Single-Pillar Recalls (Valsartan)")
    ax2.set_ylim(0, 112)
    ax2.legend(loc="lower right", fontsize=8.2)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_sips_vs_lp_single_pillar.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    t0 = time.perf_counter()
    print("[1/5] Running Experiment 1: Real openFDA historical cohort (18 drug-AE pairs)...")
    records, trajectories = run_experiment_1_historical_cohort()

    print("[2/5] Running Experiment 2: Monte Carlo continuous-peeking & notoriety FWER audit...")
    exp2 = run_experiment_2_peeking_fwer_mc()

    print("[3/5] Running Experiment 3: Weber/media double-scaling invariance & Semaglutide 2026...")
    exp3 = run_experiment_3_weber_invariance_stress(trajectories)

    print("[4/5] Running Experiment 4: SIPS_infty vs L_p power-mean blindness on real cohort...")
    exp4 = run_experiment_4_sips_vs_lp_analysis(records)

    print("[5/5] Generating 5 publication-grade 300 DPI figures...")
    build_figures(records, trajectories, exp2, exp3, exp4)

    # Summary statistics for Experiment 1
    pos = [r for r in records if r["role"] == "positive"]
    neg = [r for r in records if r["role"] == "negative"]
    watch = [r for r in records if r["role"] == "watchlist"]

    pos_leads = [r["fdaradar_lead_q"] for r in pos if r["fdaradar_lead_q"] is not None]
    eproc_leads = [r["eproc_g15_lead_q"] for r in pos if r["eproc_g15_lead_q"] is not None]

    # ChEMBL cross-check count
    chembl_count = sum(
        len(load_json(RAW_DIR / f"chembl_warnings_{off}.json").get("drug_warnings", []))
        for off in (0, 100, 200)
        if (RAW_DIR / f"chembl_warnings_{off}.json").exists()
    )

    lean_sha = hashlib.sha256((ROOT / "lean" / "FDARadarCore.lean").read_bytes()).hexdigest()
    summary = {
        "positive_count": len(pos),
        "negative_count": len(neg),
        "watchlist_count": len(watch),
        "fdaradar_sensitivity_pct": round(100.0 * sum(r["fdaradar_sips_detected"] for r in pos) / len(pos), 1),
        "fdaradar_eproc_sensitivity_pct": round(100.0 * sum(r["eproc_g15_detected"] for r in pos) / len(pos), 1),
        "fdaradar_eproc_fpr_pct": round(100.0 * sum(r["eproc_g15_detected"] for r in neg) / len(neg), 1),
        "fdaradar_eproc_specificity_pct": round(100.0 * sum(not r["eproc_g15_detected"] for r in neg) / len(neg), 1),
        "fdaradar_sips_fpr_pct": round(100.0 * sum(r["fdaradar_sips_detected"] for r in neg) / len(neg), 1),
        "fdaradar_sips_specificity_pct": round(100.0 * sum(not r["fdaradar_sips_detected"] for r in neg) / len(neg), 1),
        "naive_prr_sensitivity_pct": round(100.0 * sum(r["naive_prr_detected"] for r in pos) / len(pos), 1),
        "naive_prr_fpr_pct": round(100.0 * sum(r["naive_prr_detected"] for r in neg) / len(neg), 1),
        "naive_ror_sensitivity_pct": round(100.0 * sum(r["naive_ror_detected"] for r in pos) / len(pos), 1),
        "naive_ror_fpr_pct": round(100.0 * sum(r["naive_ror_detected"] for r in neg) / len(neg), 1),
        "naive_bcpnn_sensitivity_pct": round(100.0 * sum(r["naive_bcpnn_detected"] for r in pos) / len(pos), 1),
        "naive_bcpnn_fpr_pct": round(100.0 * sum(r["naive_bcpnn_detected"] for r in neg) / len(neg), 1),
        "median_lead_quarters_fdaradar": float(np.median(pos_leads)) if pos_leads else 0.0,
        "mean_lead_quarters_fdaradar": round(float(np.mean(pos_leads)), 2) if pos_leads else 0.0,
        "median_lead_quarters_eproc_only": float(np.median(eproc_leads)) if eproc_leads else 0.0,
        "l1_red_detection_on_positives_pct": round(100.0 * sum(r["audit"]["lp1_score_0_100"] > 70.0 for r in pos) / len(pos), 1),
        "l2_red_detection_on_positives_pct": round(100.0 * sum(r["audit"]["lp2_score_0_100"] > 70.0 for r in pos) / len(pos), 1),
        "sips_red_detection_on_positives_pct": round(100.0 * sum(r["audit"]["sips_score_0_100"] > 70.0 for r in pos) / len(pos), 1),
        "chembl_warnings_indexed": chembl_count,
        "lean_core_sha256": lean_sha,
        "runtime_seconds": round(time.perf_counter() - t0, 2),
    }

    payload = {
        "summary": summary,
        "experiment_1_cohort": records,
        "experiment_2_peeking_mc": exp2,
        "experiment_3_weber_stress": exp3,
        "experiment_4_sips_vs_lp": exp4,
    }
    out_file = RES_DIR / "all_experiments.json"
    out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    res_sha = hashlib.sha256(out_file.read_bytes()).hexdigest()

    print("\n=== FDARADAR REAL-WORLD BENCHMARK SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print(f"Results JSON SHA-256: {res_sha}")
    print("\n--- Per-Drug Cohort Breakdown ---")
    for r in records:
        aud = r["audit"]
        print(
            f"{r['role']:9s} | {r['id']:26s} | SIPS={aud['sips_score_0_100']:5.1f} ({aud['regime']:6s}) | "
            f"L1={aud['lp1_score_0_100']:4.1f} L2={aud['lp2_score_0_100']:4.1f} | "
            f"ROR={aud['ror_obs']:6.2f} (lo={aud['ror_low_gamma']:5.2f}) | "
            f"FDARadar={str(r['fdaradar_first_q']):6s} (lead={str(r['fdaradar_lead_q']):>4s}Q) | "
            f"nPRR={str(r['naive_prr_first_q']):6s} nROR={str(r['naive_ror_first_q']):6s} nBCP={str(r['naive_bcpnn_first_q']):6s}"
        )


if __name__ == "__main__":
    main()
