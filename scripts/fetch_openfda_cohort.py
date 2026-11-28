#!/usr/bin/env python3
"""
Fetch and cache 100% real pharmacovigilance data for FDARadar using the official
Antigravity for Science plugin wrapper scripts:
  - openfda-database (scripts/openfda_query.py)
  - clinical-trials-database (scripts/clinical_trials_api.py)
  - chembl-database (scripts/chembl_api.py)

All raw JSON outputs are cached under ./data/raw/ so repeated runs consume 0 API calls.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

OPENFDA_SCRIPT = Path(
    "/Users/fabien/.gemini/config/plugins/scientific-literature/skills/"
    "openfda_database/scripts/openfda_query.py"
)
CT_SCRIPT = Path(
    "/Users/fabien/.gemini/config/plugins/scientific-literature/skills/"
    "clinical_trials_database/scripts/clinical_trials_api.py"
)
CHEMBL_SCRIPT = Path(
    "/Users/fabien/.gemini/config/plugins/chemistry/skills/"
    "chembl_database/scripts/chembl_api.py"
)

# Benchmark Cohort: 8 Historical Positive FDA Safety Catalysts + 8 Matched Negative Controls + 2 Active 2026 Cases
COHORT = [
    # --- 8 POSITIVE HISTORICAL FDA SAFETY CATALYSTS (post-2004) ---
    {
        "id": "rosiglitazone_mi",
        "drug": "ROSIGLITAZONE",
        "brand": "AVANDIA",
        "reaction": "MYOCARDIAL INFARCTION",
        "role": "positive",
        "event_type": "FDA Boxed Warning (CV/MI)",
        "event_date": "2007-11-14",
        "event_quarter": "2007Q4",
        "start_quarter": "2004Q1",
        "end_quarter": "2010Q4",
        "therapeutic_class": "Antidiabetic (TZD)",
    },
    {
        "id": "ciprofloxacin_tendon",
        "drug": "CIPROFLOXACIN",
        "brand": "CIPRO",
        "reaction": "TENDON RUPTURE",
        "role": "positive",
        "event_type": "FDA Boxed Warning (Tendinitis/Tendon Rupture)",
        "event_date": "2008-07-08",
        "event_quarter": "2008Q3",
        "start_quarter": "2004Q1",
        "end_quarter": "2011Q4",
        "therapeutic_class": "Antibiotic (Fluoroquinolone)",
    },
    {
        "id": "varenicline_suicidal",
        "drug": "VARENICLINE",
        "brand": "CHANTIX",
        "reaction": "SUICIDAL IDEATION",
        "role": "positive",
        "event_type": "FDA Boxed Warning (Neuropsychiatric)",
        "event_date": "2009-07-01",
        "event_quarter": "2009Q3",
        "start_quarter": "2006Q2",
        "end_quarter": "2012Q4",
        "therapeutic_class": "Smoking Cessation",
    },
    {
        "id": "pioglitazone_bladder",
        "drug": "PIOGLITAZONE",
        "brand": "ACTOS",
        "reaction": "BLADDER CANCER",
        "role": "positive",
        "event_type": "FDA Safety Comm & Label Warning (Bladder Cancer)",
        "event_date": "2011-06-15",
        "event_quarter": "2011Q2",
        "start_quarter": "2004Q1",
        "end_quarter": "2014Q4",
        "therapeutic_class": "Antidiabetic (TZD)",
    },
    {
        "id": "valsartan_recall",
        "drug": "VALSARTAN",
        "brand": "DIOVAN",
        "reaction": "BLADDER CANCER",
        "role": "positive",
        "event_type": "FDA Class I Recall (NDMA Contamination)",
        "event_date": "2018-07-13",
        "event_quarter": "2018Q3",
        "start_quarter": "2012Q1",
        "end_quarter": "2021Q4",
        "therapeutic_class": "Antihypertensive (ARB)",
    },
    {
        "id": "tofacitinib_pe",
        "drug": "TOFACITINIB",
        "brand": "XELJANZ",
        "reaction": "PULMONARY EMBOLISM",
        "role": "positive",
        "event_type": "FDA Boxed Warning (Thrombosis/PE & MACE)",
        "event_date": "2019-07-26",
        "event_quarter": "2019Q3",
        "start_quarter": "2013Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Immunology (JAK Inhibitor)",
    },
    {
        "id": "montelukast_suicidal",
        "drug": "MONTELUKAST",
        "brand": "SINGULAIR",
        "reaction": "SUICIDAL IDEATION",
        "role": "positive",
        "event_type": "FDA Boxed Warning (Neuropsychiatric)",
        "event_date": "2020-03-04",
        "event_quarter": "2020Q1",
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Respiratory / Allergy",
    },
    {
        "id": "ranitidine_cancer",
        "drug": "RANITIDINE",
        "brand": "ZANTAC",
        "reaction": "BLADDER CANCER",
        "role": "positive",
        "event_type": "FDA Market Withdrawal (NDMA Contamination)",
        "event_date": "2020-04-01",
        "event_quarter": "2020Q2",
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "GI / H2 Blocker",
    },
    # --- 8 MATCHED THERAPEUTIC-CLASS NEGATIVE CONTROLS ---
    {
        "id": "metformin_tendon",
        "drug": "METFORMIN",
        "brand": "GLUCOPHAGE",
        "reaction": "TENDON RUPTURE",
        "role": "negative",
        "event_type": "Negative Control (No FDA Tendon Signal)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Antidiabetic (Biguanide)",
    },
    {
        "id": "amoxicillin_tendon",
        "drug": "AMOXICILLIN",
        "brand": "AMOXIL",
        "reaction": "TENDON RUPTURE",
        "role": "negative",
        "event_type": "Negative Control (Antibiotic Comparator)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2004Q1",
        "end_quarter": "2014Q4",
        "therapeutic_class": "Antibiotic (Penicillin)",
    },
    {
        "id": "cetirizine_suicidal",
        "drug": "CETIRIZINE",
        "brand": "ZYRTEC",
        "reaction": "SUICIDAL IDEATION",
        "role": "negative",
        "event_type": "Negative Control (Allergy Comparator)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Respiratory / Allergy",
    },
    {
        "id": "sitagliptin_bladder",
        "drug": "SITAGLIPTIN",
        "brand": "JANUVIA",
        "reaction": "BLADDER CANCER",
        "role": "negative",
        "event_type": "Negative Control (T2DM Comparator)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2008Q1",
        "end_quarter": "2018Q4",
        "therapeutic_class": "Antidiabetic (DPP-4)",
    },
    {
        "id": "lisinopril_bladder",
        "drug": "LISINOPRIL",
        "brand": "PRINIVIL",
        "reaction": "BLADDER CANCER",
        "role": "negative",
        "event_type": "Negative Control (Antihypertensive Comparator)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Antihypertensive (ACEi)",
    },
    {
        "id": "omeprazole_pe",
        "drug": "OMEPRAZOLE",
        "brand": "PRILOSEC",
        "reaction": "PULMONARY EMBOLISM",
        "role": "negative",
        "event_type": "Negative Control (GI Comparator)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "GI / PPI",
    },
    {
        "id": "levothyroxine_mi",
        "drug": "LEVOTHYROXINE",
        "brand": "SYNTHROID",
        "reaction": "MYOCARDIAL INFARCTION",
        "role": "negative",
        "event_type": "Negative Control (Chronic Endocrine Baseline)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2004Q1",
        "end_quarter": "2014Q4",
        "therapeutic_class": "Endocrine (Thyroid)",
    },
    {
        "id": "atorvastatin_suicidal",
        "drug": "ATORVASTATIN",
        "brand": "LIPITOR",
        "reaction": "SUICIDAL IDEATION",
        "role": "negative",
        "event_type": "Negative Control (High-Volume Blockbuster)",
        "event_date": None,
        "event_quarter": None,
        "start_quarter": "2012Q1",
        "end_quarter": "2022Q4",
        "therapeutic_class": "Cardiovascular (Statin)",
    },
    # --- 2 LIVE 2026 ACTIVE SURVEILLANCE / WEBER-NOISE STRESS CASES ---
    {
        "id": "semaglutide_gastroparesis",
        "drug": "SEMAGLUTIDE",
        "brand": "OZEMPIC",
        "reaction": "GASTROPARESIS",
        "role": "watchlist",
        "event_type": "Active 2026 Surveillance (GLP-1 Weber/Media Surge)",
        "event_date": "2023-09-22",
        "event_quarter": "2023Q3",
        "start_quarter": "2018Q1",
        "end_quarter": "2026Q3",
        "therapeutic_class": "GLP-1 Receptor Agonist",
    },
    {
        "id": "finasteride_suicidal",
        "drug": "FINASTERIDE",
        "brand": "PROPECIA",
        "reaction": "SUICIDAL IDEATION",
        "role": "watchlist",
        "event_type": "Active 2026 Surveillance (High-Notoriety Post-Marketing)",
        "event_date": "2022-06-09",
        "event_quarter": "2022Q2",
        "start_quarter": "2012Q1",
        "end_quarter": "2026Q3",
        "therapeutic_class": "5-Alpha Reductase Inhibitor",
    },
]


def run_cmd(cmd: list[str], out_path: Path) -> bool:
    if out_path.exists() and out_path.stat().st_size > 20:
        return True
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # Write sentinel error object so we record 404/empty cleanly without crashing
        if "404" in res.stderr or "No matches" in res.stderr or "NOT_FOUND" in res.stderr:
            out_path.write_text(json.dumps({"results": [], "meta": {"results": {"total": 0}}, "_empty": True}))
            return True
        print(f"WARN cmd failed for {out_path.name}: {res.stderr.strip()[:200]}", file=sys.stderr)
        return False
    time.sleep(0.28)
    return True


def openfda_count(search: str | None, count_field: str, out_path: Path, limit: int = 1000) -> bool:
    cmd = ["uv", "run", str(OPENFDA_SCRIPT), "count", "--category", "drug", "--endpoint", "event",
           "--count_field", count_field, "--output", str(out_path)]
    if search:
        cmd.extend(["--search", search])
    return run_cmd(cmd, out_path)


def openfda_search(endpoint: str, search: str, out_path: Path, limit: int = 10) -> bool:
    cmd = ["uv", "run", str(OPENFDA_SCRIPT), "search", "--category", "drug", "--endpoint", endpoint,
           "--search", search, "--limit", str(limit), "--output", str(out_path)]
    return run_cmd(cmd, out_path)


def drug_query(drug: str, brand: str) -> str:
    return f'(patient.drug.openfda.generic_name:"{drug}"+OR+patient.drug.medicinalproduct:"{drug}"+OR+patient.drug.medicinalproduct:"{brand}")'


def main() -> None:
    manifest_path = ROOT / "data" / "cohort_manifest.json"
    manifest_path.write_text(json.dumps(COHORT, indent=2))

    # 1. Global FAERS daily report baseline (1 call)
    print("[1/5] Fetching global FAERS baseline receivedate distribution...")
    openfda_count(None, "receivedate", RAW_DIR / "global_all_dates.json")

    # 2. Global FAERS reaction baselines for unique target MedDRA PTs
    unique_reactions = sorted({c["reaction"] for c in COHORT})
    print(f"[2/5] Fetching {len(unique_reactions)} global reaction receivedate series...")
    for rx in unique_reactions:
        slug = rx.lower().replace(" ", "_")
        rx_enc = rx.replace(" ", "+")
        q = f'patient.reaction.reactionmeddrapt.exact:"{rx_enc}"'
        openfda_count(q, "receivedate", RAW_DIR / f"global_rx_{slug}_dates.json")

    # 3. Per-drug FAERS totals, reaction series, seriousness counts, enforcement, labels
    seen_drugs: set[str] = set()
    print(f"[3/5] Fetching {len(COHORT)} drug-event series + severity + enforcement + label...")
    for item in COHORT:
        drug = item["drug"]
        brand = item["brand"]
        rx = item["reaction"]
        rx_enc = rx.replace(" ", "+")
        dslug = drug.lower().replace(" ", "_")
        dq = drug_query(drug, brand)

        if drug not in seen_drugs:
            seen_drugs.add(drug)
            openfda_count(dq, "receivedate", RAW_DIR / f"drug_{dslug}_all_dates.json")
            openfda_count(f"{dq}+AND+serious:1", "receivedate", RAW_DIR / f"drug_{dslug}_serious_dates.json")
            openfda_count(f"{dq}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1)", "receivedate", RAW_DIR / f"drug_{dslug}_severe_dates.json")
            openfda_search("enforcement", f'(openfda.generic_name:"{drug}"+OR+product_description:"{drug}"+OR+product_description:"{brand}")', RAW_DIR / f"enf_{dslug}.json", limit=100)
            openfda_search("label", f'(openfda.generic_name:"{drug}"+OR+openfda.brand_name:"{brand}")', RAW_DIR / f"label_{dslug}.json", limit=5)

        rx_q = f'{dq}+AND+patient.reaction.reactionmeddrapt.exact:"{rx_enc}"'
        openfda_count(rx_q, "receivedate", RAW_DIR / f"pair_{item['id']}_dates.json")
        openfda_count(f"{rx_q}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1+OR+seriousnesshospitalization:1)", "receivedate", RAW_DIR / f"pair_{item['id']}_severe_dates.json")

    # 4. ClinicalTrials.gov terminated / suspended trials for each unique drug
    print(f"[4/5] Fetching ClinicalTrials.gov terminated studies for {len(seen_drugs)} drugs...")
    for drug in sorted(seen_drugs):
        dslug = drug.lower().replace(" ", "_")
        out_ct = RAW_DIR / f"ct_{dslug}_terminated.json"
        cmd = [
            "uv", "run", str(CT_SCRIPT), "search",
            "--intervention", drug.title(),
            "--status", "TERMINATED",
            "--fields", "NCTId,BriefTitle,OverallStatus,WhyStopped,Phase,StartDate,CompletionDate",
            "--limit", "50",
            "--count-total",
            "--output", str(out_ct),
        ]
        run_cmd(cmd, out_ct)

    # 5. ChEMBL drug warnings catalog (cross-validation reference)
    print("[5/5] Fetching ChEMBL drug_warning records...")
    for offset in [0, 100, 200]:
        out_ch = RAW_DIR / f"chembl_warnings_{offset}.json"
        cmd = [
            "uv", "run", str(CHEMBL_SCRIPT), "drug_warning",
            "--limit", "100",
            "--offset", str(offset),
            "--output", str(out_ch),
        ]
        run_cmd(cmd, out_ch)

    files = list(RAW_DIR.glob("*.json"))
    print(f"DONE: {len(files)} raw real-world JSON files cached in {RAW_DIR}")


if __name__ == "__main__":
    main()
