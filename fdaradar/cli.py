"""Command-line interface for FDARadar (`fdaradar`)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from .eprocess import SequentialEProcess
from .openfda_client import (
    OpenFDAClient,
    aggregate_daily_to_quarterly,
    build_quarterly_stream,
    parse_ct_safety_terminations,
    parse_enforcement_recalls,
    parse_label_boxed_warning,
)
from .sips import compute_safety_audit


def cmd_audit(args: argparse.Namespace) -> int:
    client = OpenFDAClient(cache_dir=Path(args.cache_dir) if args.cache_dir else None)
    drug = args.drug.strip().upper()
    reaction = args.reaction.strip().upper() if args.reaction else None

    if not reaction:
        top = client.top_reactions_for_drug(drug, limit=10)
        if not top:
            print(json.dumps({"error": f"No openFDA FAERS events found for drug '{drug}'"}))
            return 1
        reaction = top[0][0]

    d_enc = drug.replace(" ", "+")
    r_enc = reaction.replace(" ", "+")
    dq = f'(patient.drug.openfda.generic_name:"{d_enc}"+OR+patient.drug.medicinalproduct:"{d_enc}")'
    rq = f'{dq}+AND+patient.reaction.reactionmeddrapt.exact:"{r_enc}"'

    g_all = aggregate_daily_to_quarterly(client.count_event(None, "receivedate").get("results", []))
    g_rx = aggregate_daily_to_quarterly(
        client.count_event(f'patient.reaction.reactionmeddrapt.exact:"{r_enc}"', "receivedate").get("results", [])
    )
    d_all = aggregate_daily_to_quarterly(client.count_event(dq, "receivedate").get("results", []))
    p_all = aggregate_daily_to_quarterly(client.count_event(rq, "receivedate").get("results", []))
    p_sev = aggregate_daily_to_quarterly(
        client.count_event(
            f"{rq}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1+OR+seriousnesshospitalization:1)",
            "receivedate",
        ).get("results", [])
    )
    d_sev = aggregate_daily_to_quarterly(
        client.count_event(
            f"{dq}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1)", "receivedate"
        ).get("results", [])
    )

    c1, c2 = parse_enforcement_recalls(client.search_enforcement(drug))
    bw = parse_label_boxed_warning(client.search_label(drug))
    ct_n, _ = parse_ct_safety_terminations(client.search_ct_terminated(drug))

    stream = build_quarterly_stream(
        g_all, g_rx, d_all, p_all, p_sev, d_sev,
        start_quarter=args.start_quarter, end_quarter=args.end_quarter,
    )
    eproc = SequentialEProcess(gamma=args.gamma, alpha=args.alpha).run(stream)
    report = compute_safety_audit(
        drug=drug,
        reaction=reaction,
        quarters=stream,
        eproc_result=eproc,
        class1_recalls=c1,
        class2_recalls=c2,
        has_boxed_warning=bw,
        ct_safety_terminations=ct_n,
        gamma=args.gamma,
    )
    print(json.dumps(asdict(report), indent=2))
    return 0


def cmd_verify_lean(_args: argparse.Namespace) -> int:
    script = Path(__file__).resolve().parent.parent / "lean" / "verify_lean.sh"
    if not script.exists():
        print(f"ERROR: Lean verification script not found at {script}", file=sys.stderr)
        return 1
    return subprocess.run(["bash", str(script)]).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fdaradar",
        description="FDARadar: Anytime-Valid Sequential Pharmacovigilance & FDA Safety-Signal Auditor",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Audit a drug (and optional MedDRA reaction PT) via live openFDA API")
    p_audit.add_argument("--drug", required=True, help="Generic or brand drug name (e.g. TOFACITINIB, SEMAGLUTIDE)")
    p_audit.add_argument("--reaction", default=None, help="MedDRA Preferred Term (optional; auto-selects top AE)")
    p_audit.add_argument("--gamma", type=float, default=1.5, help="Manski-Rosenbaum notoriety shield Gamma >= 1.0")
    p_audit.add_argument("--alpha", type=float, default=0.05, help="Anytime-valid Ville Type-I error budget alpha")
    p_audit.add_argument("--start-quarter", default="2012Q1", help="Start quarter (YYYYQ#)")
    p_audit.add_argument("--end-quarter", default="2026Q3", help="End quarter (YYYYQ#)")
    p_audit.add_argument("--cache-dir", default=None, help="Optional cache directory for API responses")
    p_audit.set_defaults(func=cmd_audit)

    p_lean = sub.add_parser("verify-lean", help="Run Lean 4 kernel formal verification & axiom audit")
    p_lean.set_defaults(func=cmd_verify_lean)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
