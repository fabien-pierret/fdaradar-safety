"""
Official live connector for openFDA (drug/event, drug/enforcement, drug/label) and
ClinicalTrials.gov API v2, with quarterly aggregation and deterministic local caching.

Never logs or prints API keys. Reads optional `FDA_API_KEY` from environment if set.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .eprocess import QuarterlyObservation

OPENFDA_BASE = "https://api.fda.gov/drug"
CT_BASE = "https://clinicaltrials.gov/api/v2/studies"

SAFETY_STOP_PATTERNS = re.compile(
    r"\b(safety|toxicit|adverse|mortality|death|cardiovascular|malignan|cancer|hepatic|liver|thrombo|embolism|hazard|benefit/risk)\b",
    re.IGNORECASE,
)
SAFETY_NEGATION_PATTERNS = re.compile(
    r"(?:\bno\s+(?:new\s+|identified\s+|related\s+)?safety\b"
    r"|\bnot\s+(?:related|due|attributed)\s+to\s+(?:any\s+)?safety\b"
    r"|\bunrelated\s+to\s+(?:any\s+)?safety\b"
    r"|\bwithout\s+(?:any\s+)?safety\b"
    r"|\bnon[-\s]safety\b"
    r"|\bbusiness\s+priorities\b"
    r"|\bnot\s+for\s+safety\b"
    r"|\bsafety\s+benefit\b)",
    re.IGNORECASE,
)
SYSTEMIC_RECALL_PATTERNS = re.compile(
    r"\b(ndma|ndea|nitrosamine|nitrosodimethylamine|carcinogen|benzene|market\s+withdrawal|toxicity|adverse\s+event|fatal)\b",
    re.IGNORECASE,
)
PACKAGING_RECALL_PATTERNS = re.compile(
    r"\b(label\s+mix|labeling|mislabel|packaging|carton|blister|bottle|print|barcode|expiry|expiration|content\s+uniformity|dissolution|stability|cross\s+contamination\s+with\s+other\s+products)\b",
    re.IGNORECASE,
)


def date_to_quarter(yyyymmdd: str) -> str | None:
    """Convert openFDA YYYYMMDD date string to 'YYYYQ#' quarter label."""
    if not yyyymmdd or len(yyyymmdd) < 6 or not yyyymmdd[:6].isdigit():
        return None
    year = int(yyyymmdd[:4])
    month = int(yyyymmdd[4:6])
    if year < 2004 or year > 2030 or not (1 <= month <= 12):
        return None
    q = (month - 1) // 3 + 1
    return f"{year}Q{q}"


def quarter_index(q: str) -> int:
    """Monotonic integer index for quarter string 'YYYYQ#' (e.g. '2004Q1' -> 8016)."""
    return int(q[:4]) * 4 + (int(q[5]) - 1)


def quarter_diff(q_later: str, q_earlier: str) -> int:
    """Number of quarters between q_later and q_earlier (> 0 if q_later is after q_earlier)."""
    return quarter_index(q_later) - quarter_index(q_earlier)


def aggregate_daily_to_quarterly(results: list[dict[str, Any]]) -> dict[str, int]:
    """Aggregate openFDA `count=receivedate` daily buckets (`[{time, count}]`) into quarters."""
    out: dict[str, int] = defaultdict(int)
    for row in results:
        t = str(row.get("time", ""))
        cnt = int(row.get("count", 0))
        q = date_to_quarter(t)
        if q:
            out[q] += cnt
    return dict(out)


def parse_enforcement_recalls(
    data: dict[str, Any], max_date_yyyymmdd: str | None = None
) -> tuple[int, int]:
    """
    Count unique systemic safety recalls vs routine manufacturing/packaging recalls.
    Treats both Class I non-packaging safety recalls AND systemic carcinogen/nitrosamine/NDMA
    recalls as systemic safety crises (Pillar 4 RED), while preventing isolated single-lot
    packaging/label typos from triggering false molecule-wide RED alarms.
    """
    systemic = 0
    routine = 0
    seen: set[str] = set()
    for row in data.get("results", []):
        init_dt = str(row.get("recall_initiation_date", "") or row.get("report_date", ""))
        if max_date_yyyymmdd and init_dt and init_dt > max_date_yyyymmdd:
            continue
        key = str(row.get("event_id") or row.get("recall_number") or init_dt)
        if key in seen:
            continue
        seen.add(key)
        cls = str(row.get("classification", "")).strip().upper()
        reason = str(row.get("reason_for_recall", "") or "")
        is_systemic = bool(SYSTEMIC_RECALL_PATTERNS.search(reason))
        is_packaging = bool(PACKAGING_RECALL_PATTERNS.search(reason)) and not is_systemic
        if is_systemic or (cls == "CLASS I" and not is_packaging):
            systemic += 1
        elif cls in ("CLASS I", "CLASS II"):
            routine += 1
    return (systemic, routine)


def parse_label_boxed_warning(data: dict[str, Any]) -> bool:
    """Detect presence of an official FDA Boxed Warning in `drug/label` SPL records."""
    for row in data.get("results", []):
        bw = row.get("boxed_warning")
        if isinstance(bw, list) and any(str(x).strip() for x in bw):
            return True
        if isinstance(bw, str) and bw.strip():
            return True
    return False


def parse_ct_safety_terminations(
    data: dict[str, Any], max_year: int | None = None
) -> tuple[int, list[dict[str, str]]]:
    """Count ClinicalTrials.gov terminated trials whose `whyStopped` genuinely cites safety/toxicity."""
    matches: list[dict[str, str]] = []
    for study in data.get("studies", []):
        proto = study.get("protocolSection", {})
        status_mod = proto.get("statusModule", {})
        why = str(status_mod.get("whyStopped", "") or "")
        if not why or not SAFETY_STOP_PATTERNS.search(why):
            continue
        if SAFETY_NEGATION_PATTERNS.search(why):
            continue
        comp_dt = str(
            (status_mod.get("completionDateStruct") or {}).get("date", "")
            or (status_mod.get("startDateStruct") or {}).get("date", "")
        )
        if max_year and len(comp_dt) >= 4 and comp_dt[:4].isdigit():
            if int(comp_dt[:4]) > max_year:
                continue
        nct = str(proto.get("identificationModule", {}).get("nctId", ""))
        matches.append({"nct_id": nct, "why_stopped": why[:180], "date": comp_dt})
    return (len(matches), matches)


def build_quarterly_stream(
    global_all: dict[str, int],
    global_rx: dict[str, int],
    drug_all: dict[str, int],
    pair_all: dict[str, int],
    pair_severe: dict[str, int] | None = None,
    drug_severe: dict[str, int] | None = None,
    start_quarter: str = "2004Q1",
    end_quarter: str = "2026Q3",
) -> list[QuarterlyObservation]:
    """Assemble an ordered quarterly stream of 2x2 contingency increments from aggregated maps."""
    pair_severe = pair_severe or {}
    drug_severe = drug_severe or {}
    s_idx = quarter_index(start_quarter)
    e_idx = quarter_index(end_quarter)

    all_q = sorted(
        (q for q in global_all if s_idx <= quarter_index(q) <= e_idx),
        key=quarter_index,
    )
    stream: list[QuarterlyObservation] = []
    for q in all_q:
        tot_g = global_all.get(q, 0)
        rx_g = global_rx.get(q, 0)
        tot_d = drug_all.get(q, 0)
        a = min(pair_all.get(q, 0), tot_d, rx_g)
        b = max(0, tot_d - a)
        c = max(0, rx_g - a)
        d = max(0, tot_g - a - b - c)
        sev_p = min(a, pair_severe.get(q, 0))
        sev_d = min(tot_d, drug_severe.get(q, 0))
        stream.append(
            QuarterlyObservation(
                quarter=q, a=a, b=b, c=c, d=d, severe_pair=sev_p, severe_drug=sev_d
            )
        )
    return stream


@dataclass
class OpenFDAClient:
    """Rate-limited live client for openFDA and ClinicalTrials.gov API v2."""

    api_key: str | None = None
    timeout: float = 20.0
    min_delay_sec: float = 0.28
    cache_dir: Path | None = None

    def __post_init__(self) -> None:
        if self.api_key is None:
            self.api_key = os.environ.get("FDA_API_KEY") or None
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._last_call = 0.0

    def _get_json(self, url: str, cache_name: str | None = None) -> dict[str, Any]:
        if self.cache_dir and cache_name:
            cp = self.cache_dir / cache_name
            if cp.exists():
                return json.loads(cp.read_text(encoding="utf-8"))
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.min_delay_sec:
            time.sleep(self.min_delay_sec - elapsed)
        req = urllib.request.Request(url, headers={"User-Agent": "FDARadar/0.1.0 (WallStreetDebug)"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                data = {"results": [], "meta": {"results": {"total": 0}}}
            else:
                raise
        finally:
            self._last_call = time.monotonic()
        if self.cache_dir and cache_name:
            (self.cache_dir / cache_name).write_text(json.dumps(data), encoding="utf-8")
        return data

    def _fda_url(self, endpoint: str, params: dict[str, str]) -> str:
        # Preserve openFDA '+' boolean syntax inside search strings
        parts = []
        for k, v in params.items():
            if k == "search":
                parts.append(f"search={urllib.parse.quote(v, safe=':+[]\"()_.')}")
            else:
                parts.append(f"{k}={urllib.parse.quote(v, safe='.')}")
        if self.api_key:
            parts.append(f"api_key={urllib.parse.quote(self.api_key, safe='')}")
        return f"{OPENFDA_BASE}/{endpoint}.json?" + "&".join(parts)

    def count_event(self, search: str | None, count_field: str, cache_name: str | None = None) -> dict[str, Any]:
        params: dict[str, str] = {"count": count_field}
        if search:
            params["search"] = search
        return self._get_json(self._fda_url("event", params), cache_name=cache_name)

    def search_enforcement(self, drug: str, limit: int = 100) -> dict[str, Any]:
        d = drug.strip().upper().replace(" ", "+")
        q = f'(openfda.generic_name:"{d}"+OR+product_description:"{d}")'
        return self._get_json(self._fda_url("enforcement", {"search": q, "limit": str(limit)}))

    def search_label(self, drug: str, limit: int = 5) -> dict[str, Any]:
        d = drug.strip().upper().replace(" ", "+")
        q = f'(openfda.generic_name:"{d}"+OR+openfda.brand_name:"{d}")'
        return self._get_json(self._fda_url("label", {"search": q, "limit": str(limit)}))

    def top_reactions_for_drug(self, drug: str, limit: int = 10) -> list[tuple[str, int]]:
        d = drug.strip().upper().replace(" ", "+")
        q = f'(patient.drug.openfda.generic_name:"{d}"+OR+patient.drug.medicinalproduct:"{d}")'
        data = self.count_event(q, "patient.reaction.reactionmeddrapt.exact")
        return [(str(r["term"]), int(r["count"])) for r in data.get("results", [])[:limit]]

    def search_ct_terminated(self, drug: str, limit: int = 50) -> dict[str, Any]:
        params = urllib.parse.urlencode(
            {
                "query.intr": drug.strip().title(),
                "filter.overallStatus": "TERMINATED",
                "fields": "NCTId,BriefTitle,OverallStatus,WhyStopped,Phase,StartDate,CompletionDate",
                "pageSize": str(limit),
                "countTotal": "true",
            }
        )
        return self._get_json(f"{CT_BASE}?{params}")
