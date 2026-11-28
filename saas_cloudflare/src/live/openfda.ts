/**
 * Live Edge openFDA & ClinicalTrials.gov v2 Connector + Embedded 20-Pair Benchmark Resolver
 *
 * - Instant (<5 ms) lookup & live Gamma/alpha recomputation for all 20 verified benchmark drugs
 *   (matching both generic name and brand name, e.g., OZEMPIC -> SEMAGLUTIDE, SINGULAIR -> MONTELUKAST).
 * - Live parallel edge queries to official openFDA (`drug/event`, `drug/enforcement`, `drug/label`)
 *   and ClinicalTrials.gov API v2 (`TERMINATED` studies) for ANY arbitrary generic or brand drug name.
 */

import { COHORT_BUNDLE_RAW } from "../generated/assets.ts";
import {
  computeSafetyAudit,
  fullManskiAnalysis,
  makeTableFromCounts,
  runSequentialEProcess,
} from "../math/fdaradar.ts";
import type {
  EProcessResult,
  QuarterlyObservation,
  SafetyAuditReport,
} from "../math/fdaradar.ts";

export interface CohortEntry {
  id: string;
  drug: string;
  brand: string;
  reaction: string;
  role: "positive" | "negative" | "watchlist";
  event_type: string;
  event_date: string | null;
  event_quarter: string | null;
  eval_end_quarter: string;
  therapeutic_class: string;
  class1_recalls: number;
  class2_recalls: number;
  class1_recalls_all_time: number;
  class2_recalls_all_time: number;
  has_boxed_warning: boolean;
  has_boxed_warning_current: boolean;
  ct_safety_terminations: number;
  ct_safety_examples: Array<{ nct_id: string; why_stopped: string; date: string }>;
  fdaradar_lead_q: number | null;
  quarters: Array<[string, number, number, number, number, number, number]>;
}

export interface CohortBundle {
  generated_date: string;
  summary: Record<string, unknown>;
  global_all_quarters: Record<string, number>;
  cohort: CohortEntry[];
}

export interface AuditApiResponse {
  source: "benchmark_cohort_causal" | "live_openfda_edge";
  query_drug: string;
  resolved_drug: string;
  brand: string | null;
  reaction: string;
  available_reactions: Array<{ term: string; count: number }>;
  role: string;
  event_type: string | null;
  event_date: string | null;
  event_quarter: string | null;
  eval_end_quarter: string;
  therapeutic_class: string | null;
  gamma: number;
  alpha: number;
  lead_quarters_vs_fda: number | null;
  audit: SafetyAuditReport;
  eprocess_summary: {
    signal_detected: boolean;
    first_signal_quarter: string | null;
    max_log_wealth: number;
    threshold_log_e: number;
    anytime_p_value: number;
    naive_prr_first_quarter: string | null;
    naive_ror_first_quarter: string | null;
    naive_bcpnn_first_quarter: string | null;
  };
  manski_sensitivity_sweep: Array<{
    gamma: number;
    ror_low: number;
    ror_high: number;
    prr_low: number;
    prr_high: number;
    survives_tau2: boolean;
  }>;
  ct_safety_examples: Array<{ nct_id: string; why_stopped: string; date: string }>;
  series: Array<{
    q: string;
    a: number;
    n_drug: number;
    share_pct: number;
    log_w: number;
    run_max_w: number;
    cum_ror: number;
  }>;
  totals: {
    cum_a: number;
    cum_b: number;
    cum_c: number;
    cum_d: number;
    n_quarters: number;
  };
}

let cachedBundle: CohortBundle | null = null;
export function getCohortBundle(): CohortBundle {
  if (!cachedBundle) {
    cachedBundle = JSON.parse(COHORT_BUNDLE_RAW) as CohortBundle;
  }
  return cachedBundle;
}

const SAFETY_STOP_RE =
  /\b(safety|toxicit|adverse|mortality|death|cardiovascular|malignan|cancer|hepatic|liver|thrombo|embolism|hazard|benefit\/risk)\b/i;
const SAFETY_NEG_RE =
  /(?:\bno\s+(?:new\s+|identified\s+|related\s+)?safety\b|\bnot\s+(?:related|due|attributed)\s+to\s+(?:any\s+)?safety\b|\bunrelated\s+to\s+(?:any\s+)?safety\b|\bwithout\s+(?:any\s+)?safety\b|\bnon[-\s]safety\b|\bbusiness\s+priorities\b|\bnot\s+for\s+safety\b|\bsafety\s+benefit\b)/i;
const SYSTEMIC_RECALL_RE =
  /\b(ndma|ndea|nitrosamine|nitrosodimethylamine|carcinogen|benzene|market\s+withdrawal|toxicity|adverse\s+event|fatal)\b/i;
const PACKAGING_RECALL_RE =
  /\b(label\s+mix|labeling|mislabel|packaging|carton|blister|bottle|print|barcode|expiry|expiration|content\s+uniformity|dissolution|stability|cross\s+contamination\s+with\s+other\s+products)\b/i;

// Common generic non-clinical MedDRA admin terms to skip when auto-picking a drug's top clinical AE
const ADMIN_AE_SKIP = new Set([
  "DRUG INEFFECTIVE",
  "OFF LABEL USE",
  "PRODUCT DOSE OMISSION ISSUE",
  "INAPPROPRIATE SCHEDULE OF PRODUCT ADMINISTRATION",
  "PRODUCT USE IN UNAPPROVED INDICATION",
  "WRONG TECHNIQUE IN PRODUCT USAGE PROCESS",
  "PRODUCT USE ISSUE",
  "NO ADVERSE EVENT",
  "THERAPEUTIC RESPONSE UNEXPECTED",
  "CONDITION AGGRAVATED",
  "PRESCRIBED UNDERDOSE",
  "ACCIDENTAL UNDERDOSE",
  "INCORRECT DOSE ADMINISTERED",
  "DEVICE ISSUE",
  "INJECTION SITE PAIN",
  "PRODUCT STORAGE ERROR",
  "EXPIRED PRODUCT ADMINISTERED",
]);

function dateToQuarter(yyyymmdd: string): string | null {
  if (!yyyymmdd || yyyymmdd.length < 6 || !/^\d{6}/.test(yyyymmdd)) return null;
  const year = Number(yyyymmdd.slice(0, 4));
  const month = Number(yyyymmdd.slice(4, 6));
  if (year < 2004 || year > 2030 || month < 1 || month > 12) return null;
  return `${year}Q${Math.floor((month - 1) / 3) + 1}`;
}

export function quarterIndex(q: string): number {
  return Number(q.slice(0, 4)) * 4 + (Number(q.slice(5, 6)) - 1);
}

export function quarterDiff(qLater: string, qEarlier: string): number {
  return quarterIndex(qLater) - quarterIndex(qEarlier);
}

function aggregateDailyToQuarterly(
  rows: Array<{ time?: string; count?: number }> | undefined
): Record<string, number> {
  const out: Record<string, number> = {};
  if (!Array.isArray(rows)) return out;
  for (const row of rows) {
    const q = dateToQuarter(String(row.time ?? ""));
    if (q) out[q] = (out[q] ?? 0) + Number(row.count ?? 0);
  }
  return out;
}

function parseEnforcementRecalls(data: { results?: Array<Record<string, unknown>> }): [number, number] {
  let systemic = 0;
  let routine = 0;
  const seen = new Set<string>();
  for (const row of data.results ?? []) {
    const key = String(row.event_id ?? row.recall_number ?? row.recall_initiation_date ?? "");
    if (!key || seen.has(key)) continue;
    seen.add(key);
    const cls = String(row.classification ?? "").trim().toUpperCase();
    const reason = String(row.reason_for_recall ?? "");
    const isSys = SYSTEMIC_RECALL_RE.test(reason);
    const isPkg = PACKAGING_RECALL_RE.test(reason) && !isSys;
    if (isSys || (cls === "CLASS I" && !isPkg)) {
      systemic += 1;
    } else if (cls === "CLASS I" || cls === "CLASS II") {
      routine += 1;
    }
  }
  return [systemic, routine];
}

function parseLabelBoxedWarning(data: { results?: Array<Record<string, unknown>> }): {
  hasBoxedWarning: boolean;
  genericName: string | null;
  brandName: string | null;
} {
  let hasBoxedWarning = false;
  let genericName: string | null = null;
  let brandName: string | null = null;
  for (const row of data.results ?? []) {
    const bw = row.boxed_warning;
    if (Array.isArray(bw) && bw.some((x) => String(x).trim().length > 0)) {
      hasBoxedWarning = true;
    } else if (typeof bw === "string" && bw.trim().length > 0) {
      hasBoxedWarning = true;
    }
    const ofda = (row.openfda ?? {}) as Record<string, unknown>;
    if (!genericName && Array.isArray(ofda.generic_name) && ofda.generic_name[0]) {
      genericName = String(ofda.generic_name[0]).toUpperCase();
    }
    if (!brandName && Array.isArray(ofda.brand_name) && ofda.brand_name[0]) {
      brandName = String(ofda.brand_name[0]).toUpperCase();
    }
  }
  return { hasBoxedWarning, genericName, brandName };
}

function parseCtTerminated(data: { studies?: Array<Record<string, unknown>> }): {
  count: number;
  examples: Array<{ nct_id: string; why_stopped: string; date: string }>;
} {
  const examples: Array<{ nct_id: string; why_stopped: string; date: string }> = [];
  for (const study of data.studies ?? []) {
    const proto = (study.protocolSection ?? {}) as Record<string, unknown>;
    const statusMod = (proto.statusModule ?? {}) as Record<string, unknown>;
    const why = String(statusMod.whyStopped ?? "");
    if (!why || !SAFETY_STOP_RE.test(why) || SAFETY_NEG_RE.test(why)) continue;
    const compObj = (statusMod.completionDateStruct ?? statusMod.startDateStruct ?? {}) as Record<
      string,
      unknown
    >;
    const idMod = (proto.identificationModule ?? {}) as Record<string, unknown>;
    examples.push({
      nct_id: String(idMod.nctId ?? ""),
      why_stopped: why.slice(0, 180),
      date: String(compObj.date ?? ""),
    });
  }
  return { count: examples.length, examples: examples.slice(0, 5) };
}

function encodeOpenFdaSearch(raw: string): string {
  // Preserve openFDA boolean '+' syntax, quotes, colons, parens, dots
  return raw
    .replace(/%/g, "%25")
    .replace(/ /g, "+")
    .replace(/"/g, "%22");
}

async function fetchJsonSafe<T>(url: string, timeoutMs = 9500): Promise<T | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const resp = await fetch(url, {
      headers: { "User-Agent": "FDARadar/0.1.0 (https://fda.wallstreetdebug.com)" },
      signal: controller.signal,
    });
    if (!resp.ok) return null;
    return (await resp.json()) as T;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

function buildAuditResponsePayload(params: {
  source: "benchmark_cohort_causal" | "live_openfda_edge";
  queryDrug: string;
  resolvedDrug: string;
  brand: string | null;
  reaction: string;
  availableReactions: Array<{ term: string; count: number }>;
  role: string;
  eventType: string | null;
  eventDate: string | null;
  eventQuarter: string | null;
  evalEndQuarter: string;
  therapeuticClass: string | null;
  gamma: number;
  alpha: number;
  quarters: QuarterlyObservation[];
  eproc: EProcessResult;
  audit: SafetyAuditReport;
  ctExamples: Array<{ nct_id: string; why_stopped: string; date: string }>;
}): AuditApiResponse {
  const { quarters, eproc, audit, eventQuarter } = params;
  let cumA = 0;
  let cumB = 0;
  let cumC = 0;
  let cumD = 0;
  for (const q of quarters) {
    cumA += q.a;
    cumB += q.b;
    cumC += q.c;
    cumD += q.d;
  }
  const tbl = makeTableFromCounts(cumA, cumB, cumC, cumD);

  const sweepGammas = [1.0, 1.5, 2.0, 3.0];
  const manskiSweep = sweepGammas.map((g) => {
    const m = fullManskiAnalysis(tbl, g, 1.0, 2.0);
    return {
      gamma: g,
      ror_low: Math.round(m.ror_low * 1000) / 1000,
      ror_high: Math.round(m.ror_high * 1000) / 1000,
      prr_low: Math.round(m.prr_low * 1000) / 1000,
      prr_high: Math.round(m.prr_high * 1000) / 1000,
      survives_tau2: m.ror_low > 2.0,
    };
  });

  let leadQ: number | null = null;
  if (eventQuarter) {
    if (eproc.first_signal_quarter) {
      leadQ = quarterDiff(eventQuarter, eproc.first_signal_quarter);
    } else if (audit.class1_recalls >= 1) {
      leadQ = 0;
    }
  }

  const series = eproc.steps.map((s) => {
    const nDrug = s.a + s.b;
    return {
      q: s.quarter,
      a: s.a,
      n_drug: nDrug,
      share_pct: nDrug > 0 ? Math.round(((100 * s.a) / nDrug) * 1000) / 1000 : 0,
      log_w: Math.round(s.log_wealth * 100) / 100,
      run_max_w: Math.round(s.running_max_log_wealth * 100) / 100,
      cum_ror: Math.round(s.cum_ror * 100) / 100,
    };
  });

  return {
    source: params.source,
    query_drug: params.queryDrug,
    resolved_drug: params.resolvedDrug,
    brand: params.brand,
    reaction: params.reaction,
    available_reactions: params.availableReactions,
    role: params.role,
    event_type: params.eventType,
    event_date: params.eventDate,
    event_quarter: params.eventQuarter,
    eval_end_quarter: params.evalEndQuarter,
    therapeutic_class: params.therapeuticClass,
    gamma: params.gamma,
    alpha: params.alpha,
    lead_quarters_vs_fda: leadQ,
    audit,
    eprocess_summary: {
      signal_detected: eproc.signal_detected,
      first_signal_quarter: eproc.first_signal_quarter,
      max_log_wealth: Math.round(eproc.max_log_wealth * 1000) / 1000,
      threshold_log_e: Math.round(eproc.threshold_log_e * 1000) / 1000,
      anytime_p_value: eproc.anytime_p_value,
      naive_prr_first_quarter: eproc.naive_prr_first_quarter,
      naive_ror_first_quarter: eproc.naive_ror_first_quarter,
      naive_bcpnn_first_quarter: eproc.naive_bcpnn_first_quarter,
    },
    manski_sensitivity_sweep: manskiSweep,
    ct_safety_examples: params.ctExamples,
    series,
    totals: {
      cum_a: cumA,
      cum_b: cumB,
      cum_c: cumC,
      cum_d: cumD,
      n_quarters: quarters.length,
    },
  };
}

export function auditCohortEntry(
  entry: CohortEntry,
  queryDrug: string,
  gamma = 1.5,
  alpha = 0.05
): AuditApiResponse {
  const quarters: QuarterlyObservation[] = entry.quarters.map(
    ([quarter, a, b, c, d, severe_pair, severe_drug]) => ({
      quarter,
      a,
      b,
      c,
      d,
      severe_pair,
      severe_drug,
    })
  );
  const eproc = runSequentialEProcess(quarters, { gamma, alpha });
  const audit = computeSafetyAudit({
    drug: entry.drug,
    reaction: entry.reaction,
    quarters,
    eprocResult: eproc,
    class1Recalls: entry.class1_recalls,
    class2Recalls: entry.class2_recalls,
    hasBoxedWarning: entry.has_boxed_warning,
    ctSafetyTerminations: entry.ct_safety_terminations,
    gamma,
  });

  return buildAuditResponsePayload({
    source: "benchmark_cohort_causal",
    queryDrug,
    resolvedDrug: entry.drug,
    brand: entry.brand,
    reaction: entry.reaction,
    availableReactions: [{ term: entry.reaction, count: quarters.reduce((s, q) => s + q.a, 0) }],
    role: entry.role,
    eventType: entry.event_type,
    eventDate: entry.event_date,
    eventQuarter: entry.event_quarter,
    evalEndQuarter: entry.eval_end_quarter,
    therapeuticClass: entry.therapeutic_class,
    gamma,
    alpha,
    quarters,
    eproc,
    audit,
    ctExamples: entry.ct_safety_examples,
  });
}

export function findCohortMatch(drugInput: string, reactionInput: string | null): CohortEntry | null {
  const normDrug = drugInput.trim().toUpperCase();
  const normRx = reactionInput?.trim().toUpperCase() || null;
  const bundle = getCohortBundle();

  // Exact match on generic or brand name (or id)
  const matches = bundle.cohort.filter(
    (c) =>
      c.drug.toUpperCase() === normDrug ||
      c.brand.toUpperCase() === normDrug ||
      c.id.toUpperCase() === normDrug
  );
  if (matches.length === 0) return null;
  if (!normRx) return matches[0];
  const exactRx = matches.find((c) => c.reaction.toUpperCase() === normRx);
  return exactRx ?? null; // If user explicitly asked for a DIFFERENT reaction on a cohort drug, fetch live openFDA!
}

export async function runDrugAudit(params: {
  drug: string;
  reaction?: string | null;
  gamma?: number;
  alpha?: number;
  forceLive?: boolean;
}): Promise<AuditApiResponse> {
  const cleanDrug = params.drug.trim().replace(/[^a-zA-Z0-9\s\-]/g, "").slice(0, 80);
  if (!cleanDrug) {
    throw new Error("Please enter a valid drug or brand name.");
  }
  const gamma = Math.max(1.0, Math.min(5.0, Number(params.gamma ?? 1.5) || 1.5));
  const alpha = Math.max(0.001, Math.min(0.25, Number(params.alpha ?? 0.05) || 0.05));
  const cleanRx = params.reaction
    ? params.reaction.trim().replace(/[^a-zA-Z0-9\s\-\/]/g, "").slice(0, 100).toUpperCase()
    : null;

  // 1. Check instant embedded 20-pair benchmark cohort first (unless forceLive or custom reaction)
  if (!params.forceLive) {
    const match = findCohortMatch(cleanDrug, cleanRx);
    if (match) {
      return auditCohortEntry(match, cleanDrug.toUpperCase(), gamma, alpha);
    }
  }

  // 2. Live openFDA + ClinicalTrials.gov v2 Edge Audit for ANY drug/brand
  const upperInput = cleanDrug.toUpperCase();
  const encInput = upperInput.replace(/\s+/g, "+");

  // Stage A: Label (resolves brand -> generic + Boxed Warning) & Top reactions in parallel
  const labelUrl = `https://api.fda.gov/drug/label.json?search=${encodeOpenFdaSearch(
    `(openfda.generic_name:"${encInput}"+OR+openfda.brand_name:"${encInput}")`
  )}&limit=5`;

  const dqInput = `(patient.drug.openfda.generic_name:"${encInput}"+OR+patient.drug.openfda.brand_name:"${encInput}"+OR+patient.drug.medicinalproduct:"${encInput}")`;
  const topRxUrl = `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(
    dqInput
  )}&count=patient.reaction.reactionmeddrapt.exact`;

  const [labelJson, topRxJson] = await Promise.all([
    fetchJsonSafe<{ results?: Array<Record<string, unknown>> }>(labelUrl),
    fetchJsonSafe<{ results?: Array<{ term: string; count: number }> }>(topRxUrl),
  ]);

  const labelInfo = parseLabelBoxedWarning(labelJson ?? {});
  // Prefer clean single generic token if label resolved a brand name (e.g. OZEMPIC -> SEMAGLUTIDE, KEYTRUDA -> PEMBROLIZUMAB)
  const resolvedDrug =
    labelInfo.genericName && labelInfo.genericName.length <= 42 && !labelInfo.genericName.includes(",")
      ? labelInfo.genericName
      : upperInput;
  const encResolved = resolvedDrug.replace(/\s+/g, "+");
  const dq =
    resolvedDrug !== upperInput
      ? `(patient.drug.openfda.generic_name:"${encResolved}"+OR+patient.drug.medicinalproduct:"${encResolved}"+OR+patient.drug.medicinalproduct:"${encInput}")`
      : dqInput;

  // If topRx on raw input was empty but label resolved generic name, retry topRx on resolvedDrug
  let topReactions: Array<{ term: string; count: number }> = (topRxJson?.results ?? [])
    .slice(0, 20)
    .map((r) => ({ term: String(r.term).toUpperCase(), count: Number(r.count) }));
  if (topReactions.length === 0 && resolvedDrug !== upperInput) {
    const retryTop = await fetchJsonSafe<{ results?: Array<{ term: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(dq)}&count=patient.reaction.reactionmeddrapt.exact`
    );
    topReactions = (retryTop?.results ?? [])
      .slice(0, 20)
      .map((r) => ({ term: String(r.term).toUpperCase(), count: Number(r.count) }));
  }

  if (topReactions.length === 0 && !cleanRx) {
    throw new Error(
      `No openFDA FAERS reports found for "${cleanDrug}". Try an FDA generic or brand name (e.g., Semaglutide, Ozempic, Keytruda, Eliquis, Valsartan).`
    );
  }

  // Pick top clinical MedDRA reaction (skipping non-clinical admin/dose-omission terms) unless user specified one
  const clinicalTop = topReactions.filter((r) => !ADMIN_AE_SKIP.has(r.term));
  const chosenReaction =
    cleanRx ?? (clinicalTop[0]?.term ?? topReactions[0]?.term ?? "ADVERSE DRUG REACTION");
  const encRx = chosenReaction.replace(/\s+/g, "+");

  const rq = `${dq}+AND+patient.reaction.reactionmeddrapt.exact:"${encRx}"`;

  // Stage B: Parallel upstream queries using pre-embedded global_all_quarters baseline
  const [gRxJson, dAllJson, pAllJson, pSevJson, dSevJson, enfJson, ctJson] = await Promise.all([
    fetchJsonSafe<{ results?: Array<{ time: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(
        `patient.reaction.reactionmeddrapt.exact:"${encRx}"`
      )}&count=receivedate`
    ),
    fetchJsonSafe<{ results?: Array<{ time: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(dq)}&count=receivedate`
    ),
    fetchJsonSafe<{ results?: Array<{ time: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(rq)}&count=receivedate`
    ),
    fetchJsonSafe<{ results?: Array<{ time: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(
        `${rq}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1+OR+seriousnesshospitalization:1)`
      )}&count=receivedate`
    ),
    fetchJsonSafe<{ results?: Array<{ time: string; count: number }> }>(
      `https://api.fda.gov/drug/event.json?search=${encodeOpenFdaSearch(
        `${dq}+AND+(seriousnessdeath:1+OR+seriousnesslifethreatening:1)`
      )}&count=receivedate`
    ),
    fetchJsonSafe<{ results?: Array<Record<string, unknown>> }>(
      `https://api.fda.gov/drug/enforcement.json?search=${encodeOpenFdaSearch(
        `(openfda.generic_name:"${encResolved}"+OR+product_description:"${encResolved}")`
      )}&limit=100`
    ),
    fetchJsonSafe<{ studies?: Array<Record<string, unknown>> }>(
      `https://clinicaltrials.gov/api/v2/studies?query.intr=${encodeURIComponent(
        resolvedDrug
      )}&filter.overallStatus=TERMINATED&fields=NCTId,BriefTitle,OverallStatus,WhyStopped,StartDate,CompletionDate&pageSize=50`
    ),
  ]);

  const bundle = getCohortBundle();
  const gAll = bundle.global_all_quarters;
  const gRx = aggregateDailyToQuarterly(gRxJson?.results);
  const dAll = aggregateDailyToQuarterly(dAllJson?.results);
  const pAll = aggregateDailyToQuarterly(pAllJson?.results);
  const pSev = aggregateDailyToQuarterly(pSevJson?.results);
  const dSev = aggregateDailyToQuarterly(dSevJson?.results);

  const drugQuarters = Object.keys(dAll).sort((x, y) => quarterIndex(x) - quarterIndex(y));
  if (drugQuarters.length === 0) {
    throw new Error(
      `openFDA returned zero dated FAERS quarters for "${resolvedDrug}". Please try a generic molecule name.`
    );
  }
  const startQ = drugQuarters[0];
  const endQ = drugQuarters[drugQuarters.length - 1];
  const sIdx = quarterIndex(startQ);
  const eIdx = quarterIndex(endQ);

  const allQ = Object.keys(gAll)
    .filter((q) => {
      const idx = quarterIndex(q);
      return idx >= sIdx && idx <= eIdx;
    })
    .sort((x, y) => quarterIndex(x) - quarterIndex(y));

  const stream: QuarterlyObservation[] = allQ.map((q) => {
    const totG = gAll[q] ?? 0;
    const rxG = gRx[q] ?? 0;
    const totD = dAll[q] ?? 0;
    const a = Math.min(pAll[q] ?? 0, totD, rxG);
    const b = Math.max(0, totD - a);
    const c = Math.max(0, rxG - a);
    const d = Math.max(0, totG - a - b - c);
    return {
      quarter: q,
      a,
      b,
      c,
      d,
      severe_pair: Math.min(a, pSev[q] ?? 0),
      severe_drug: Math.min(totD, dSev[q] ?? 0),
    };
  });

  const [c1, c2] = parseEnforcementRecalls(enfJson ?? {});
  const ctParsed = parseCtTerminated(ctJson ?? {});
  const eproc = runSequentialEProcess(stream, { gamma, alpha });
  const audit = computeSafetyAudit({
    drug: resolvedDrug,
    reaction: chosenReaction,
    quarters: stream,
    eprocResult: eproc,
    class1Recalls: c1,
    class2Recalls: c2,
    hasBoxedWarning: labelInfo.hasBoxedWarning,
    ctSafetyTerminations: ctParsed.count,
    gamma,
  });

  return buildAuditResponsePayload({
    source: "live_openfda_edge",
    queryDrug: upperInput,
    resolvedDrug,
    brand: labelInfo.brandName ?? (resolvedDrug !== upperInput ? upperInput : null),
    reaction: chosenReaction,
    availableReactions: (clinicalTop.length > 0 ? clinicalTop : topReactions).slice(0, 8),
    role: "live_surveillance",
    eventType: "Live openFDA FAERS + Enforcement + ClinicalTrials.gov v2 Audit",
    eventDate: null,
    eventQuarter: null,
    evalEndQuarter: endQ,
    therapeuticClass: "Live openFDA Query",
    gamma,
    alpha,
    quarters: stream,
    eproc,
    audit,
    ctExamples: ctParsed.examples,
  });
}
