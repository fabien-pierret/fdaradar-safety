#!/usr/bin/env python3
"""
Anti-Collision Locked Shared Synchronization for PROJET I (FDARadar).

Acquires an exclusive `fcntl.flock(LOCK_EX)` lock on `/tmp/wsd_shared_sync.lock`,
re-reads the latest on-disk contents of every shared file INSIDE the lock, and
performs an idempotent incremental merge ONLY for Projet_I_FDARadar without ever
overwriting or dropping entries written concurrently by Projects C/D/E/F/G/H.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOCK_PATH = Path("/tmp/wsd_shared_sync.lock")
CATALOGUE_PATH = Path("/Users/fabien/Jeff-Paroddy-base-propre/partage/catalogue_projets_fabien.json")
JOBS_PATH = Path("/Users/fabien/.hermes/profiles/jeffchef/cron/jobs.json")
HUB_DIR = Path("/Users/fabien/Desktop/Projet_A_EvolveGuard_Numerai/wallstreetdebug_hub")
PROJ_ROOT = Path("/Users/fabien/Desktop/Projet_I_FDA_Safety_Signal_Auditor")

FDARADAR_CARDS: list[dict[str, Any]] = [
    {
        "id": "fdaradar_peeking_fwer_6x_fix",
        "projet": "Projet_I_FDARadar",
        "sujet": "Standard FDA FAERS screens (ROR & BCPNN) false-alarm on 75% of clean controls vs 12.5% for FDARadar",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Explain why classical static FAERS disproportionality (ROR/BCPNN) explodes to 75% FPR on matched clean drugs (and 100% MC FWER under Gamma=1.5 notoriety), whereas FDARadar's anytime-valid Gamma-robust e-process cuts false alarms 6x to 12.5% (0.0% unconfounded).",
        "image": str(PROJ_ROOT / "sim/figures/fig3_peeking_fwer_notoriety.png"),
        "faits": [
            {
                "fait": "Across 8 real matched therapeutic-class negative controls in openFDA FAERS (2004Q1-2026Q3), Naive ROR and Naive BCPNN trigger 75.0% false alarms (6/8) vs 12.5% (1/8; 0/7 unconfounded) for FDARadar's Gamma=1.5 anytime-valid e-process.",
                "extrait": "6x false-alarm reduction: 12.5% FPR vs 75.0% Naive ROR & BCPNN on real openFDA controls",
                "url": "https://fda.wallstreetdebug.com",
            },
            {
                "fait": "In 800-replicate x 40-quarter sequential peeking Monte Carlo under Gamma=1.5 differential notoriety, Naive ROR/BCPNN collapse to 100.0% FWER and Naive PRR to 26.12%, while FDARadar holds 0.00% FWER (0.25% at Gamma=2.0).",
                "extrait": "0.00% FWER at Gamma=1.5 vs 100.0% Naive ROR/BCPNN collapse over 40 quarterly looks",
                "url": "https://github.com/fabien-pierret/fdaradar-safety",
            },
        ],
    },
    {
        "id": "fdaradar_early_leadtime_8q_median",
        "projet": "Projet_I_FDARadar",
        "sujet": "FDARadar caught 9/10 historical FDA Boxed Warnings & Recalls a median 2.0 years early (+8.0 quarters)",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Highlight strictly causal pre-action openFDA benchmark: 90% sensitivity (9/10), +8.0Q median (+11.9Q mean) lead time — Montelukast +32Q, Pioglitazone +27Q, Ciprofloxacin +16Q — while transparently noting Tofacitinib PE as an honest RCT-first FAERS lag miss.",
        "image": str(PROJ_ROOT / "sim/figures/fig1_historical_leadtime_cohort.png"),
        "faits": [
            {
                "fait": "Strictly causal retrospective evaluation across 10 post-2004 FDA safety catalysts (zero post-warning leakage): 90.0% sensitivity (9/10), median lead +8.0 quarters (2.0 yrs), mean +11.9 quarters (Singulair +32Q, Actos +27Q, Cipro +16Q, Chantix +8Q, Invokana +8Q, Pradaxa +4Q).",
                "extrait": "90.0% sensitivity & +8.0Q median early lead before FDA boxed warnings and recalls",
                "url": "https://fda.wallstreetdebug.com",
            },
            {
                "fait": "Full scientific honesty: Tofacitinib (Xeljanz) pulmonary embolism was flagged first in randomized ORAL Surveillance data before FAERS lagged; our causal pre-2019Q3 cutoff scores it transparently as a miss (35.0 GREEN).",
                "extrait": "Strictly causal pre-action cutoffs with transparent Tofacitinib RCT-first lag miss",
                "url": "https://fabien-pierret.github.io/fdaradar-safety/",
            },
        ],
    },
    {
        "id": "fdaradar_manski_unity_ozempic",
        "projet": "Projet_I_FDARadar",
        "sujet": "Manski-Rosenbaum breakdown points & the Lean 4 Unity Identity (Gamma*_PRR(1) = ROR_obs) on Ozempic",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Show how FDARadar replaces vague 'media hype' debates with exact Manski-Rosenbaum breakdown points (Lean 4 proved Unity Identity Gamma*_PRR(1)=ROR_obs): Semaglutide/Ozempic impaired gastric emptying (4,272 reports, ROR 107.4) survives up to Gamma*=53.7x notoriety.",
        "image": str(PROJ_ROOT / "sim/figures/fig4_manski_sensitivity_weber.png"),
        "faits": [
            {
                "fait": "Theorem 1 in lean/FDARadarCore.lean proves sharp Manski-Rosenbaum envelopes for ROR and general 2-parameter (Gamma1, Gamma0) PRR with exact attainability in (0,1]^4, plus the exact Unity Breakdown Identity Gamma*_PRR(1) = ROR_obs.",
                "extrait": "Sharp 2-param Manski-Rosenbaum envelopes & exact Unity Breakdown Identity proved in Lean 4",
                "url": "https://github.com/fabien-pierret/fdaradar-safety/blob/main/lean/FDARadarCore.lean",
            },
            {
                "fait": "Live 2026 openFDA watchlist: Semaglutide (Ozempic) -> IMPAIRED GASTRIC EMPTYING has 4,272 reports, ROR = 107.44, Manski lower bound 71.62 at Gamma=1.5, and breakdown point Gamma* = 53.72x.",
                "extrait": "Ozempic impaired gastric emptying: 4,272 reports, ROR 107.44, breakdown Gamma* = 53.72x",
                "url": "https://fda.wallstreetdebug.com/?drug=SEMAGLUTIDE",
            },
        ],
    },
    {
        "id": "fdaradar_weber_surge_zero_bias",
        "projet": "Projet_I_FDARadar",
        "sujet": "Weber media surges distort raw FAERS counts 10x — double-scaling invariance keeps error at 0.000%",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Contrast naive raw-count velocity (exploding 1.625 to 16.250 under a 10x publicity wave on real Atorvastatin quarters) against FDARadar's Lean 4-proved reaction-share & PRR velocity (identically 1.699823, 0.000% distortion).",
        "image": str(PROJ_ROOT / "sim/figures/fig4_manski_sensitivity_weber.png"),
        "faits": [
            {
                "fait": "Lean 4 Theorems 4A-4C prove exact two-quarter simultaneous double-scaling invariance of reaction-share velocity and PRR velocity under arbitrary multiplicative brand publicity surges (k1, k2 > 0), while naive raw-count velocity diverges linearly.",
                "extrait": "Two-quarter Weber double-scaling invariance proved in Lean 4 (Theorems 4A-4C)",
                "url": "https://github.com/fabien-pierret/fdaradar-safety/blob/main/lean/FDARadarCore.lean",
            },
            {
                "fait": "Real openFDA Atorvastatin stress test (k = 1..10): raw-count velocity jumps 10x from 1.625 to 16.250, whereas FDARadar reaction-share and PRR velocities stay identically 1.699823 (0.000% distortion).",
                "extrait": "0.000% Weber surge distortion vs 10x raw-count explosion on real Atorvastatin FAERS data",
                "url": "https://fda.wallstreetdebug.com",
            },
        ],
    },
    {
        "id": "fdaradar_valsartan_sips_minimax",
        "projet": "Projet_I_FDARadar",
        "sujet": "Why L1 safety dashboards graded Valsartan's 2018 NDMA carcinogen recall GREEN (39.1) while SIPS_inf fired RED (99.0)",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Explain Theorem 3 (universal finite-p L_p power-mean blindness vs Chebyshev minimax SIPS_inf uniqueness): L1 averaging missed 7/10 historical FDA catalysts including Valsartan's 2018 NDMA recall (39.1 GREEN vs SIPS_inf 99.0 RED).",
        "image": str(PROJ_ROOT / "sim/figures/fig5_sips_vs_lp_single_pillar.png"),
        "faits": [
            {
                "fait": "During Valsartan's July 2018 NDMA carcinogen recall, slow-latency FAERS counts were still low (P1=10.0, P2=35.0, P3=12.0, P4=99.0): L1 scored 39.1 GREEN and L2 scored 53.1 ORANGE, while FDARadar SIPS_inf fired 99.0 RED unilaterally.",
                "extrait": "Valsartan 2018 NDMA recall: L1=39.1 GREEN (missed) vs SIPS_inf=99.0 RED veto",
                "url": "https://fda.wallstreetdebug.com/?drug=VALSARTAN",
            },
            {
                "fait": "Across all 10 historical FDA catalysts, SIPS_inf achieves 90.0% RED recall (9/10) vs 30.0% for L1 (3/10) and 50.0% for L2 (5/10), matching Lean 4 Theorem 3C proving blind-threshold existence for every finite p >= 1.",
                "extrait": "90.0% RED catalyst recall (SIPS_inf) vs 30.0% (L1) and 50.0% (L2)",
                "url": "https://fabien-pierret.github.io/fdaradar-safety/",
            },
        ],
    },
    {
        "id": "fdaradar_live_edge_48_lean4",
        "projet": "Projet_I_FDARadar",
        "sujet": "FDARadar: 48 zero-sorry Lean 4 theorems behind a 1-bar live openFDA & ClinicalTrials.gov edge auditor",
        "consigne": "Punchy short post (120 to 255 chars, 1 to 3 raw sentences, zero links, zero sales pitch). Build-in-public showcase of FDARadar (Mathematical Iceberg Law): 48 public (476 total kernel) Lean 4.36 theorems (0 sorry, 2-agent audited, 52/52 TS/Python/Lean parity checks) powering an instant 1-bar FDA safety-signal auditor over live openFDA & ClinicalTrials.gov v2.",
        "image": str(PROJ_ROOT / "lancement_X/vague_1_anytime_valid_faers/01_couverture_5x2.png"),
        "faits": [
            {
                "fait": "lean/FDARadarCore.lean compiles cleanly on Lean 4.36.0 with 48 public theorems (476 total kernel theorems), 0 sorry, 0 warnings, standard axioms only, independently audited by 2 agents and verified by 4-stage lean/verify_lean.sh.",
                "extrait": "48 public / 476 total Lean 4.36 theorems, 0 sorry, 2-agent audited, .olean axiom check",
                "url": "https://github.com/fabien-pierret/fdaradar-safety",
            },
            {
                "fait": "Live Cloudflare Edge app fda.wallstreetdebug.com audits any generic or brand FDA drug in seconds across FAERS, FDA Recalls, Labels & ClinicalTrials.gov v2, with 52/52 TS/Python/Lean parity checks and 1-click shareable X PNG cards.",
                "extrait": "1-bar live openFDA + ClinicalTrials.gov v2 edge auditor with 52/52 parity checks",
                "url": "https://fda.wallstreetdebug.com",
            },
        ],
    },
]

NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

FDARADAR_JOBS: list[dict[str, Any]] = [
    {
        "id": "fdaradar_vague1_20270605",
        "name": "Rappel Vague 1 FDARadar — Série X Projet I (5 juin 15h00 NY)",
        "prompt": (
            "Envoie directement ce rappel clair et concis à Fabien sur Telegram (en français, sans jargon technique) :\n\n"
            "- Aujourd'hui (samedi 5 juin 2027) : **Vague 1 FDARadar** (Les écrans FDA classiques ROR/BCPNN crient au loup sur `75%` des médicaments sains vs `12,5%` pour notre e-process anytime-valid prouvé en Lean 4 — `48` théorèmes, `0 sorry` — et `+8,0` trimestres d'avance médiane sur les rappels/black-box FDA).\n"
            "- Demande-lui s'il valide la libération des créneaux Buffer `@Jeff2k3y` de **15h30** (Article X) et **16h00** (Thread).\n"
            "- Dossier prêt à copier-coller :\n"
            "  `/Users/fabien/Desktop/Projet_I_FDA_Safety_Signal_Auditor/lancement_X/vague_1_anytime_valid_faers/`\n"
            "- Étapes : 1) Publier `ARTICLE_COMPLET.md` + `01_couverture_5x2.png` sur `x.com/compose/articles`, 2) Publier `THREAD_X_9_POSTS.md` (zéro lien dans Post 1, 9/9 posts ≤ 280 car.), 3) Épingler Post 1 pendant 7 jours."
        ),
        "skills": [],
        "skill": None,
        "model": None,
        "provider": None,
        "base_url": None,
        "script": None,
        "no_agent": False,
        "monitor_script": None,
        "monitor_url": None,
        "monitor_state": None,
        "context_from": None,
        "schedule": {
            "kind": "once",
            "run_at": "2027-06-05T15:00:00-04:00",
            "display": "once at 2027-06-05 15:00",
        },
        "schedule_display": "once at 2027-06-05 15:00",
        "repeat": {"times": 1, "completed": 0},
        "enabled": True,
        "state": "scheduled",
        "paused_at": None,
        "paused_reason": None,
        "created_at": NOW_ISO,
        "next_run_at": "2027-06-05T15:00:00-04:00",
        "last_run_at": None,
        "last_status": None,
        "last_error": None,
        "last_delivery_error": None,
        "last_delivery_unverified": None,
        "last_failure": None,
        "failure_streak": 0,
        "deliver": "origin",
        "origin": {
            "platform": "telegram",
            "chat_id": "8867796197",
            "chat_name": "Jeff Paroddy",
            "thread_id": None,
            "user_id": "8867796197",
            "scope_id": None,
        },
        "enabled_toolsets": [],
        "workdir": None,
        "attach_to_session": True,
        "timezone": "America/New_York",
        "wrap_response": False,
    },
    {
        "id": "fdaradar_vague2_20270612",
        "name": "Rappel Vague 2 FDARadar — Série X Projet I (12 juin 15h00 NY)",
        "prompt": (
            "Envoie directement ce rappel clair et concis à Fabien sur Telegram (en français, sans jargon technique) :\n\n"
            "- Aujourd'hui (samedi 12 juin 2027) : **Vague 2 FDARadar** (Bornes Manski-Rosenbaum, Identité d'Unité `Γ*_PRR(1) = ROR_obs` prouvée en Lean 4, point de rupture `53,7×` sur Ozempic gastroparésie, et invariance Weber `0,000%` de biais sous vague médiatique `10×`).\n"
            "- Demande-lui s'il valide la libération des créneaux Buffer `@Jeff2k3y` de **15h30** (Article X) et **16h00** (Thread).\n"
            "- Dossier prêt à copier-coller :\n"
            "  `/Users/fabien/Desktop/Projet_I_FDA_Safety_Signal_Auditor/lancement_X/vague_2_manski_weber_notoriety/`\n"
            "- Étapes : 1) Publier `ARTICLE_COMPLET.md` + `01_couverture_5x2.png` sur `x.com/compose/articles`, 2) Publier `THREAD_X_9_POSTS.md` (zéro lien dans Post 1, 9/9 posts ≤ 280 car.), 3) Épingler Post 1 pendant 7 jours."
        ),
        "skills": [],
        "skill": None,
        "model": None,
        "provider": None,
        "base_url": None,
        "script": None,
        "no_agent": False,
        "monitor_script": None,
        "monitor_url": None,
        "monitor_state": None,
        "context_from": None,
        "schedule": {
            "kind": "once",
            "run_at": "2027-06-12T15:00:00-04:00",
            "display": "once at 2027-06-12 15:00",
        },
        "schedule_display": "once at 2027-06-12 15:00",
        "repeat": {"times": 1, "completed": 0},
        "enabled": True,
        "state": "scheduled",
        "paused_at": None,
        "paused_reason": None,
        "created_at": NOW_ISO,
        "next_run_at": "2027-06-12T15:00:00-04:00",
        "last_run_at": None,
        "last_status": None,
        "last_error": None,
        "last_delivery_error": None,
        "last_delivery_unverified": None,
        "last_failure": None,
        "failure_streak": 0,
        "deliver": "origin",
        "origin": {
            "platform": "telegram",
            "chat_id": "8867796197",
            "chat_name": "Jeff Paroddy",
            "thread_id": None,
            "user_id": "8867796197",
            "scope_id": None,
        },
        "enabled_toolsets": [],
        "workdir": None,
        "attach_to_session": True,
        "timezone": "America/New_York",
        "wrap_response": False,
    },
    {
        "id": "fdaradar_vague3_20270619",
        "name": "Rappel Vague 3 FDARadar — Série X Projet I (19 juin 15h00 NY)",
        "prompt": (
            "Envoie directement ce rappel clair et concis à Fabien sur Telegram (en français, sans jargon technique) :\n\n"
            "- Aujourd'hui (samedi 19 juin 2027) : **Vague 3 FDARadar** (Pourquoi les scores moyens `L1` ont raté le rappel cancérigène Valsartan NDMA `39,1 VERT` alors que le veto minimax `SIPS∞` déclenche `99,0 ROUGE` + sensibilité `90%` vs `30%` + appli 1 barre live `fda.wallstreetdebug.com`).\n"
            "- Demande-lui s'il valide la libération des créneaux Buffer `@Jeff2k3y` de **15h30** (Article X) et **16h00** (Thread).\n"
            "- Dossier prêt à copier-coller :\n"
            "  `/Users/fabien/Desktop/Projet_I_FDA_Safety_Signal_Auditor/lancement_X/vague_3_sips_minimax_valsartan_saas/`\n"
            "- Étapes : 1) Publier `ARTICLE_COMPLET.md` + `01_couverture_5x2.png` sur `x.com/compose/articles`, 2) Publier `THREAD_X_9_POSTS.md` (zéro lien dans Post 1, 9/9 posts ≤ 280 car.), 3) Épingler Post 1 pendant 7 jours."
        ),
        "skills": [],
        "skill": None,
        "model": None,
        "provider": None,
        "base_url": None,
        "script": None,
        "no_agent": False,
        "monitor_script": None,
        "monitor_url": None,
        "monitor_state": None,
        "context_from": None,
        "schedule": {
            "kind": "once",
            "run_at": "2027-06-19T15:00:00-04:00",
            "display": "once at 2027-06-19 15:00",
        },
        "schedule_display": "once at 2027-06-19 15:00",
        "repeat": {"times": 1, "completed": 0},
        "enabled": True,
        "state": "scheduled",
        "paused_at": None,
        "paused_reason": None,
        "created_at": NOW_ISO,
        "next_run_at": "2027-06-19T15:00:00-04:00",
        "last_run_at": None,
        "last_status": None,
        "last_error": None,
        "last_delivery_error": None,
        "last_delivery_unverified": None,
        "last_failure": None,
        "failure_streak": 0,
        "deliver": "origin",
        "origin": {
            "platform": "telegram",
            "chat_id": "8867796197",
            "chat_name": "Jeff Paroddy",
            "thread_id": None,
            "user_id": "8867796197",
            "scope_id": None,
        },
        "enabled_toolsets": [],
        "workdir": None,
        "attach_to_session": True,
        "timezone": "America/New_York",
        "wrap_response": False,
    },
]


def atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def sync_catalogue() -> dict[str, Any]:
    data = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    cartes: list[dict[str, Any]] = data.get("cartes", [])
    other_cartes = [c for c in cartes if c.get("projet") != "Projet_I_FDARadar"]
    merged = other_cartes + FDARADAR_CARDS
    data["cartes"] = merged
    atomic_write_text(CATALOGUE_PATH, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return {
        "other_cards_preserved": len(other_cartes),
        "fdaradar_cards_added": len(FDARADAR_CARDS),
        "total_cards": len(merged),
    }


def sync_hermes_jobs() -> dict[str, Any]:
    data = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
    jobs: list[dict[str, Any]] = data.get("jobs", [])
    our_ids = {j["id"] for j in FDARADAR_JOBS}
    other_jobs = [j for j in jobs if j.get("id") not in our_ids]
    merged = other_jobs + FDARADAR_JOBS
    data["jobs"] = merged
    data["updated_at"] = NOW_ISO
    atomic_write_text(JOBS_PATH, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return {
        "other_jobs_preserved": len(other_jobs),
        "fdaradar_jobs_added": len(FDARADAR_JOBS),
        "total_jobs": len(merged),
    }


def sync_wallstreetdebug_hub() -> dict[str, Any]:
    idx_path = HUB_DIR / "index.html"
    llms_path = HUB_DIR / "llms.txt"
    html = idx_path.read_text(encoding="utf-8")
    llms = llms_path.read_text(encoding="utf-8")

    changed_html = False
    changed_llms = False

    # 1. JSON-LD sameAs incremental insertion
    if '"https://fda.wallstreetdebug.com"' not in html:
        target = '    "https://doi.org/10.5281/zenodo.24614087",'
        if target in html:
            html = html.replace(
                target,
                '    "https://github.com/fabien-pierret/fdaradar-safety",\n'
                '    "https://fda.wallstreetdebug.com",\n'
                + target,
                1,
            )
            changed_html = True

    # 2. Tool card in .tool-grid-4
    if 'href="https://fda.wallstreetdebug.com">fda.wallstreetdebug.com</a>' not in html:
        fda_card = """      <div class="tool-cell">
        <div>
          <h3>FDARadar: Sequential Pharmacovigilance &amp; Safety-Signal Auditor</h3>
          <a class="tool-domain" href="https://fda.wallstreetdebug.com">fda.wallstreetdebug.com</a>
          <p>
            Audits any FDA generic or brand drug with an anytime-valid &Gamma;-robust sequential e-process, sharp Manski-Rosenbaum notoriety bounds, Weber-invariant velocity, and 4-pillar SIPS<sub>&infin;</sub> veto over live openFDA FAERS &amp; ClinicalTrials.gov v2.
          </p>
          <ul class="clean-list">
            <li>48 Lean 4.36 theorems (476 kernel total, 0 sorry): Manski-Rosenbaum 2&times;2, Ville e-process, SIPS<sub>&infin;</sub> vs L<sub>p</sub>, Weber invariance</li>
            <li>90.0% historical FDA catalyst recall (+8.0Q median lead) vs 30.0% L<sub>1</sub>; 6&times; fewer false alarms vs ROR/BCPNN</li>
            <li>1-bar live edge auditor across openFDA Recalls/Labels/FAERS + MIT Python SDK (<code>fdaradar</code>) &amp; 52/52 TS/Py/Lean parity</li>
          </ul>
        </div>
        <div class="tool-actions">
          <a class="cta-primary cta-ink" href="https://fda.wallstreetdebug.com">Open FDARadar</a>
          <a class="text-link" href="https://fabien-pierret.github.io/fdaradar-safety/" target="_blank" rel="noopener">Preprint &amp; Lean 4</a>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="block" id="research">"""
        anchor = '    </div>\n  </div>\n</section>\n\n<section class="block" id="research">'
        if anchor in html:
            html = html.replace(anchor, fda_card, 1)
            changed_html = True

    # 3. Research table row in #research
    if "FDARadar Sequential Pharmacovigilance Preprint" not in html:
        row_html = """          <tr>
            <td><strong>FDARadar Sequential Pharmacovigilance Preprint &amp; Lean 4 Core (2026)</strong></td>
            <td class="muted">Anytime-valid &Gamma;-robust FAERS e-process, sharp 2-parameter Manski-Rosenbaum envelopes &amp; Unity Identity (&Gamma;*<sub>PRR</sub>(1) = ROR<sub>obs</sub>), Weber double-scaling invariance, 4-pillar SIPS<sub>&infin;</sub> veto on 20 real openFDA pairs.</td>
            <td class="status-verified">Lean 4 (48 public / 476 kernel theorems, 0 sorry) · MIT Package &amp; Live FDA Auditor</td>
            <td class="action-cell"><a class="text-link" href="https://fabien-pierret.github.io/fdaradar-safety/" target="_blank" rel="noopener">Preprint &amp; Code</a></td>
          </tr>
          <tr>
            <td><strong>Paper 1: Heavy-Tail Q-DSR</strong></td>"""
        anchor_row = '          <tr>\n            <td><strong>Paper 1: Heavy-Tail Q-DSR</strong></td>'
        if anchor_row in html:
            html = html.replace(anchor_row, row_html, 1)
            changed_html = True

    # 4. Club Pro list + Footer link
    if "<code>fda.wallstreetdebug.com</code>" not in html and "<code>fda</code>" not in html:
        html = re.sub(
            r"(and <code>[a-z]+\.wallstreetdebug\.com</code></li>)",
            lambda m: m.group(1).replace("</li>", ", and <code>fda.wallstreetdebug.com</code></li>"),
            html,
            count=1,
        )
        changed_html = True

    if '<a href="https://fda.wallstreetdebug.com">FDARadar</a>' not in html:
        footer_anchor = '        <a href="https://github.com/fabien-pierret" target="_blank" rel="noopener">GitHub</a>'
        if footer_anchor in html:
            html = html.replace(
                footer_anchor,
                '        <a href="https://fda.wallstreetdebug.com">FDARadar</a>\n' + footer_anchor,
                1,
            )
            changed_html = True

    # 5. Update total theorem count & live tool count dynamically ONLY if we just added FDARadar!
    if changed_html:
        # Increment any "<N> Lean 4.36 theorems" or "(<N> theorems)" count by +48
        def bump_thms(match: re.Match[str]) -> str:
            n = int(match.group(1))
            return match.group(0).replace(str(n), str(n + 48), 1)

        html = re.sub(r"\b(\d{3}) (?:standalone )?Lean 4\.36 theorems\b", bump_thms, html)
        html = re.sub(r"\((\d{3}) theorems\)", bump_thms, html)
        html = re.sub(r"all (\d+) live tools:", lambda m: f"all {int(m.group(1)) + 1} live tools:", html)
        atomic_write_text(idx_path, html)

    # 6. Incremental update to wallstreetdebug_hub/llms.txt
    if "https://fda.wallstreetdebug.com\n" not in llms and "FDARadar (Anytime-Valid" not in llms:
        # Find highest numbered tool entry
        nums = [int(m.group(1)) for m in re.finditer(r"^(\d+)\.\s+", llms, flags=re.MULTILINE)]
        next_n = (max(nums) + 1) if nums else 9
        fda_block = (
            f"\n{next_n}. FDARadar (Anytime-Valid Sequential Pharmacovigilance & FDA Safety-Signal Auditor)\n"
            f"   - Live App: https://fda.wallstreetdebug.com\n"
            f"   - Machine-Readable Spec: https://fda.wallstreetdebug.com/llms.txt\n"
            f"   - GitHub Repository (MIT): https://github.com/fabien-pierret/fdaradar-safety\n"
            f"   - GitHub Pages Research Showcase & PDF: https://fabien-pierret.github.io/fdaradar-safety/\n"
            f"   - Lean 4.36.0 Machine-Checked Proofs (0 sorry, 48 public / 476 kernel theorems, dual-agent audited): https://github.com/fabien-pierret/fdaradar-safety/blob/main/lean/FDARadarCore.lean\n"
        )
        anchor_llms = "\n## Permanent CERN Zenodo DOIs"
        if anchor_llms in llms:
            llms = llms.replace(anchor_llms, fda_block + anchor_llms, 1)
            changed_llms = True

        # Bump header count "(N Live — M Lean 4.36 Theorems, 0 sorry)"
        llms = re.sub(
            r"\((\d+) Live — (\d+) Lean 4\.36 Theorems, 0 sorry\)",
            lambda m: f"({int(m.group(1)) + 1} Live — {int(m.group(2)) + 48} Lean 4.36 Theorems, 0 sorry)",
            llms,
            count=1,
        )
        # Update Mother Thesis 3 line cleanly
        llms = llms.replace("fda.wallstreetdebug.com (FDARadar, in progress)", "fda.wallstreetdebug.com (FDARadar)")
        llms = re.sub(
            r"Mother Thesis 3 \((\d+)/3 Live(?:, (\d+) In Build)?",
            lambda m: f"Mother Thesis 3 ({min(3, int(m.group(1)) + 1)}/3 Live"
            + (f", {max(0, int(m.group(2)) - 1)} In Build" if m.group(2) and int(m.group(2)) > 1 else ""),
            llms,
            count=1,
        )
        if changed_llms:
            atomic_write_text(llms_path, llms)

    return {"hub_html_updated": changed_html, "hub_llms_updated": changed_llms}


def main() -> None:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_PATH, "a+") as lock_fd:
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX)
        try:
            res_cat = sync_catalogue()
            res_jobs = sync_hermes_jobs()
            res_hub = sync_wallstreetdebug_hub()
            print(
                json.dumps(
                    {
                        "lock_file": str(LOCK_PATH),
                        "catalogue": res_cat,
                        "hermes_cron": res_jobs,
                        "wallstreetdebug_hub": res_hub,
                    },
                    indent=2,
                )
            )
        finally:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
