/**
 * FDARadar Edge Mathematical Engine (TypeScript)
 *
 * Exact numerical parity with:
 *   - lean/FDARadarCore.lean (Theorems 1A-1C, 2A-2C, 3A-3D, 4A-4C — 48 public theorems, 0 sorry)
 *   - fdaradar/{core.py, eprocess.py, sips.py}
 */

export interface ContingencyTable {
  readonly a: number;
  readonly b: number;
  readonly c: number;
  readonly d: number;
}

export interface ManskiBounds {
  readonly ror_obs: number;
  readonly ror_low: number;
  readonly ror_high: number;
  readonly prr_obs: number;
  readonly prr_low: number;
  readonly prr_high: number;
  readonly gamma1: number;
  readonly gamma0: number;
  readonly gamma_star_ror_tau2: number;
  readonly gamma_star_prr_tau2: number;
  readonly gamma_star_prr_unity: number;
}

export interface QuarterlyObservation {
  readonly quarter: string;
  readonly a: number;
  readonly b: number;
  readonly c: number;
  readonly d: number;
  readonly severe_pair: number;
  readonly severe_drug: number;
}

export interface EProcessStep {
  readonly quarter: string;
  readonly a: number;
  readonly b: number;
  readonly c: number;
  readonly d: number;
  readonly r0_pred: number;
  readonly p0_gamma: number;
  readonly log_e_increment: number;
  readonly log_wealth: number;
  readonly running_max_log_wealth: number;
  readonly anytime_p_value: number;
  readonly triggered: boolean;
  readonly cum_ror: number;
  readonly cum_prr: number;
  readonly cum_chi2: number;
  readonly cum_ic025: number;
}

export interface EProcessResult {
  readonly gamma: number;
  readonly alpha: number;
  readonly threshold_log_e: number;
  readonly steps: EProcessStep[];
  readonly first_signal_quarter: string | null;
  readonly max_log_wealth: number;
  readonly final_log_wealth: number;
  readonly anytime_p_value: number;
  readonly signal_detected: boolean;
  readonly naive_prr_first_quarter: string | null;
  readonly naive_ror_first_quarter: string | null;
  readonly naive_bcpnn_first_quarter: string | null;
}

export type SafetyRegime = "GREEN" | "ORANGE" | "RED";

export interface PillarScores {
  readonly p1_disproportionality: number;
  readonly p2_acceleration: number;
  readonly p3_severity: number;
  readonly p4_concordance: number;
}

export interface SafetyAuditReport {
  readonly drug: string;
  readonly reaction: string;
  readonly sips_score_0_100: number;
  readonly regime: SafetyRegime;
  readonly dominant_pillar: string;
  readonly pillars: PillarScores;
  readonly pillar_regimes: Record<string, SafetyRegime>;
  readonly ror_obs: number;
  readonly ror_low_gamma: number;
  readonly ror_high_gamma: number;
  readonly prr_obs: number;
  readonly prr_low_gamma: number;
  readonly prr_high_gamma: number;
  readonly gamma_star_ror_tau2: number;
  readonly gamma_star_prr_tau2: number;
  readonly gamma_star_prr_unity: number;
  readonly max_log_evalue: number;
  readonly anytime_p_value: number;
  readonly first_eprocess_quarter: string | null;
  readonly share_velocity_ratio: number;
  readonly severity_rate_pair: number;
  readonly severity_rate_drug: number;
  readonly class1_recalls: number;
  readonly class2_recalls: number;
  readonly has_boxed_warning: boolean;
  readonly ct_safety_terminations: number;
  readonly lp1_score_0_100: number;
  readonly lp2_score_0_100: number;
}

const Z_95 = 1.959963984540054;
const DEFAULT_ALT_MULTIPLIERS = [1.35, 1.8, 2.5, 4.0, 7.0] as const;

function roundTo(val: number, digits: number): number {
  const f = Math.pow(10, digits);
  return Math.round(val * f) / f;
}

function clamp01(x: number): number {
  if (!Number.isFinite(x)) return 0;
  return Math.max(0, Math.min(1, x));
}

export function makeTableFromCounts(
  a: number,
  b: number,
  c: number,
  d: number,
  continuity = 0.5
): ContingencyTable {
  if (Math.min(a, b, c, d) < 0) {
    throw new Error("Counts must be non-negative");
  }
  if (Math.min(a, b, c, d) === 0) {
    return {
      a: a + continuity,
      b: b + continuity,
      c: c + continuity,
      d: d + continuity,
    };
  }
  return { a, b, c, d };
}

export function ror(t: ContingencyTable): number {
  return (t.a * t.d) / (t.b * t.c);
}

export function prr(t: ContingencyTable): number {
  return (t.a * (t.c + t.d)) / (t.c * (t.a + t.b));
}

export function rorCi95(t: ContingencyTable, z = Z_95): [number, number] {
  const val = ror(t);
  const se = Math.sqrt(1 / t.a + 1 / t.b + 1 / t.c + 1 / t.d);
  const lv = Math.log(val);
  return [Math.exp(lv - z * se), Math.exp(lv + z * se)];
}

export function prrChi2(t: ContingencyTable, yates = true): number {
  const n = t.a + t.b + t.c + t.d;
  let diff = Math.abs(t.a * t.d - t.b * t.c);
  if (yates) diff = Math.max(0, diff - 0.5 * n);
  const denom = (t.a + t.b) * (t.c + t.d) * (t.a + t.c) * (t.b + t.d);
  return (n * diff * diff) / denom;
}

export function bcpnnIc025(t: ContingencyTable): number {
  const total = t.a + t.b + t.c + t.d;
  const expected = ((t.a + t.b) * (t.a + t.c)) / total;
  const ic = Math.log2((t.a + 0.5) / (expected + 0.5));
  const ap = t.a + 0.5;
  return ic - 3.3 * Math.pow(ap, -0.5) - 2.0 * Math.pow(ap, -1.5);
}

export function manskiRosenbaumRorBounds(
  t: ContingencyTable,
  gamma: number
): [number, number] {
  if (!Number.isFinite(gamma) || gamma < 1) {
    throw new Error(`gamma must be finite and >= 1.0 (got ${gamma})`);
  }
  const val = ror(t);
  return [val / gamma, gamma * val];
}

export function manskiRosenbaumPrrBounds(
  t: ContingencyTable,
  gamma1: number,
  gamma0 = 1.0
): [number, number] {
  if (!Number.isFinite(gamma1) || gamma1 < 1) {
    throw new Error(`gamma1 must be finite and >= 1.0 (got ${gamma1})`);
  }
  if (!Number.isFinite(gamma0) || gamma0 < 1) {
    throw new Error(`gamma0 must be finite and >= 1.0 (got ${gamma0})`);
  }
  const low = (t.a * (gamma0 * t.c + t.d)) / (gamma0 * t.c * (t.a + gamma1 * t.b));
  const high = (gamma1 * t.a * (t.c + gamma0 * t.d)) / (t.c * (gamma1 * t.a + t.b));
  return [low, high];
}

export function breakdownPoints(
  t: ContingencyTable,
  tau = 2.0
): [number, number, number] {
  if (!Number.isFinite(tau) || tau <= 0) {
    throw new Error(`tau must be finite and > 0 (got ${tau})`);
  }
  const gRor = (t.a * t.d) / (tau * t.b * t.c);
  const gPrr = (t.a * (t.c + t.d - tau * t.c)) / (tau * t.b * t.c);
  const gUnity = (t.a * (t.c + t.d - t.c)) / (t.b * t.c);
  return [gRor, gPrr, gUnity];
}

export function fullManskiAnalysis(
  t: ContingencyTable,
  gamma1 = 1.5,
  gamma0 = 1.0,
  tau = 2.0
): ManskiBounds {
  const [rLo, rHi] = manskiRosenbaumRorBounds(t, gamma1 * gamma0);
  const [pLo, pHi] = manskiRosenbaumPrrBounds(t, gamma1, gamma0);
  const [gRor, gPrr, gUnity] = breakdownPoints(t, tau);
  return {
    ror_obs: ror(t),
    ror_low: rLo,
    ror_high: rHi,
    prr_obs: prr(t),
    prr_low: pLo,
    prr_high: pHi,
    gamma1,
    gamma0,
    gamma_star_ror_tau2: gRor,
    gamma_star_prr_tau2: gPrr,
    gamma_star_prr_unity: gUnity,
  };
}

export function reactionShare(t: ContingencyTable): number {
  return t.a / (t.a + t.b);
}

export function shareVelocity(prevT: ContingencyTable, currT: ContingencyTable): number {
  return reactionShare(currT) / reactionShare(prevT);
}

export function prrVelocity(prevT: ContingencyTable, currT: ContingencyTable): number {
  return prr(currT) / prr(prevT);
}

export function rawCountVelocity(prevT: ContingencyTable, currT: ContingencyTable): number {
  return currT.a / prevT.a;
}

export function gammaNullProb(gamma: number, r0: number): number {
  if (!Number.isFinite(gamma) || gamma < 1) {
    throw new Error(`gamma must be finite and >= 1.0 (got ${gamma})`);
  }
  if (!Number.isFinite(r0) || r0 <= 0 || r0 >= 1) {
    throw new Error(`r0 must lie strictly in (0, 1) (got ${r0})`);
  }
  return (gamma * r0) / (1 - r0 + gamma * r0);
}

export function wilsonUpperBound(k: number, n: number, z = Z_95): number {
  if (n <= 0) throw new Error("n must be > 0");
  const pHat = Math.max(0, Math.min(1, k / n));
  const z2 = z * z;
  const denom = 1 + z2 / n;
  const center = pHat + z2 / (2 * n);
  const rad = z * Math.sqrt((pHat * (1 - pHat) + z2 / (4 * n)) / n);
  return Math.min(1 - 1e-12, Math.max(1e-12, (center + rad) / denom));
}

function logSumExp(xs: number[]): number {
  let m = -Infinity;
  for (const x of xs) if (x > m) m = x;
  let sum = 0;
  for (const x of xs) sum += Math.exp(x - m);
  return m + Math.log(sum);
}

export interface EProcessOptions {
  gamma?: number;
  alpha?: number;
  altOddsMultipliers?: readonly number[];
  useWilsonUcb?: boolean;
  minDrugReportsPerQuarter?: number;
  minCumCases?: number;
}

export function runSequentialEProcess(
  quarters: readonly QuarterlyObservation[],
  opts: EProcessOptions = {}
): EProcessResult {
  const gamma = opts.gamma ?? 1.5;
  const alpha = opts.alpha ?? 0.05;
  const mults = opts.altOddsMultipliers ?? DEFAULT_ALT_MULTIPLIERS;
  const useWilsonUcb = opts.useWilsonUcb ?? true;
  const minDrugQ = opts.minDrugReportsPerQuarter ?? 5;
  const minCumCases = opts.minCumCases ?? 3;

  if (!Number.isFinite(gamma) || gamma < 1) throw new Error("gamma must be >= 1.0");
  if (!Number.isFinite(alpha) || alpha <= 0 || alpha >= 1) throw new Error("alpha must lie in (0, 1)");

  const thresholdLog = Math.log(1 / alpha);
  const logWeight = Math.log(1 / mults.length);

  let logWealth = 0;
  let runningMax = 0;
  let firstSignal: string | null = null;
  let naivePrrQ: string | null = null;
  let naiveRorQ: string | null = null;
  let naiveBcpnnQ: string | null = null;

  let cumA = 0;
  let cumB = 0;
  let cumC = 0;
  let cumD = 0;
  let prevC = 0;
  let prevD = 0;

  const steps: EProcessStep[] = [];

  for (const obs of quarters) {
    cumA += obs.a;
    cumB += obs.b;
    cumC += obs.c;
    cumD += obs.d;

    const tblCum = makeTableFromCounts(cumA, cumB, cumC, cumD);
    const cRor = ror(tblCum);
    const [cRorLo] = rorCi95(tblCum);
    const cPrr = prr(tblCum);
    const cChi2 = prrChi2(tblCum, true);
    const cIc025 = bcpnnIc025(tblCum);

    if (naivePrrQ === null && cumA >= 3 && cPrr >= 2.0 && cChi2 >= 4.0) {
      naivePrrQ = obs.quarter;
    }
    if (naiveRorQ === null && cumA >= 3 && cRorLo > 1.0) {
      naiveRorQ = obs.quarter;
    }
    if (naiveBcpnnQ === null && cumA >= 3 && cIc025 > 0.0) {
      naiveBcpnnQ = obs.quarter;
    }

    const bgC = prevC + prevD >= 1000 ? prevC : obs.c;
    const bgD = prevC + prevD >= 1000 ? prevD : obs.d;
    const bgN = bgC + bgD;
    const nDrugQ = obs.a + obs.b;

    let r0Pred: number;
    let p0G: number;
    let logInc: number;

    if (nDrugQ < minDrugQ || bgN < 100 || bgC <= 0) {
      r0Pred = Math.max(1e-6, (bgC + 0.5) / (bgN + 1.0));
      p0G = gammaNullProb(gamma, Math.min(0.999, r0Pred));
      logInc = 0;
    } else {
      r0Pred = useWilsonUcb
        ? wilsonUpperBound(bgC, bgN, Z_95)
        : Math.max(1e-8, Math.min(1 - 1e-8, bgC / bgN));
      p0G = gammaNullProb(gamma, r0Pred);
      const compLogs: number[] = [];
      for (const mult of mults) {
        let qJ = gammaNullProb(mult, p0G);
        qJ = Math.min(1 - 1e-12, Math.max(p0G + 1e-12, qJ));
        const ll =
          obs.a * (Math.log(qJ) - Math.log(p0G)) +
          obs.b * (Math.log1p(-qJ) - Math.log1p(-p0G));
        compLogs.push(logWeight + ll);
      }
      logInc = logSumExp(compLogs);
    }

    logWealth += logInc;
    if (logWealth > runningMax) runningMax = logWealth;

    const triggeredNow = runningMax >= thresholdLog && cumA >= minCumCases;
    if (firstSignal === null && triggeredNow) {
      firstSignal = obs.quarter;
    }

    const anytimeP = runningMax > 0 ? Math.min(1, Math.exp(-runningMax)) : 1;

    steps.push({
      quarter: obs.quarter,
      a: obs.a,
      b: obs.b,
      c: obs.c,
      d: obs.d,
      r0_pred: r0Pred,
      p0_gamma: p0G,
      log_e_increment: logInc,
      log_wealth: logWealth,
      running_max_log_wealth: runningMax,
      anytime_p_value: anytimeP,
      triggered: triggeredNow,
      cum_ror: cRor,
      cum_prr: cPrr,
      cum_chi2: cChi2,
      cum_ic025: cIc025,
    });

    prevC += obs.c;
    prevD += obs.d;
  }

  const finalP = runningMax > 0 ? Math.min(1, Math.exp(-runningMax)) : 1;
  return {
    gamma,
    alpha,
    threshold_log_e: thresholdLog,
    steps,
    first_signal_quarter: firstSignal,
    max_log_wealth: runningMax,
    final_log_wealth: logWealth,
    anytime_p_value: finalP,
    signal_detected: firstSignal !== null,
    naive_prr_first_quarter: naivePrrQ,
    naive_ror_first_quarter: naiveRorQ,
    naive_bcpnn_first_quarter: naiveBcpnnQ,
  };
}

export function sipsInf(r1: number, r2: number, r3: number, r4: number): number {
  return Math.max(clamp01(r1), clamp01(r2), clamp01(r3), clamp01(r4));
}

export function lpPowerMean(
  r: readonly [number, number, number, number],
  w: readonly [number, number, number, number] = [0.25, 0.25, 0.25, 0.25],
  p = 1.0
): number {
  if (p < 1) throw new Error("p must be >= 1.0");
  let s = 0;
  for (let i = 0; i < 4; i++) {
    s += w[i] * Math.pow(clamp01(r[i]), p);
  }
  return Math.pow(s, 1 / p);
}

export function classifyRegime(score0To100: number): SafetyRegime {
  if (score0To100 <= 40.0) return "GREEN";
  if (score0To100 <= 70.0) return "ORANGE";
  return "RED";
}

export function computeSafetyAudit(params: {
  drug: string;
  reaction: string;
  quarters: readonly QuarterlyObservation[];
  eprocResult: EProcessResult;
  class1Recalls?: number;
  class2Recalls?: number;
  hasBoxedWarning?: boolean;
  ctSafetyTerminations?: number;
  gamma?: number;
}): SafetyAuditReport {
  const {
    drug,
    reaction,
    quarters,
    eprocResult,
    class1Recalls = 0,
    class2Recalls = 0,
    hasBoxedWarning = false,
    ctSafetyTerminations = 0,
    gamma = 1.5,
  } = params;

  let cumA = 0;
  let cumB = 0;
  let cumC = 0;
  let cumD = 0;
  let totSevPair = 0;
  let totSevDrug = 0;
  for (const q of quarters) {
    cumA += q.a;
    cumB += q.b;
    cumC += q.c;
    cumD += q.d;
    totSevPair += q.severe_pair;
    totSevDrug += q.severe_drug;
  }

  const tbl = makeTableFromCounts(cumA, cumB, cumC, cumD);
  const manski = fullManskiAnalysis(tbl, gamma, 1.0, 2.0);

  // Pillar 1: Gamma-robust Disproportionality & Anytime-Valid E-Process
  const thresh = Math.max(1e-6, eprocResult.threshold_log_e);
  let eScore: number;
  if (eprocResult.max_log_wealth <= 0) {
    eScore = 0;
  } else if (eprocResult.max_log_wealth < thresh) {
    eScore = 0.68 * (eprocResult.max_log_wealth / thresh);
  } else {
    const excess = (eprocResult.max_log_wealth - thresh) / (2 * thresh);
    eScore = 0.72 + 0.28 * (1 - Math.exp(-excess));
  }

  let mScore: number;
  if (manski.ror_low <= 1.0) {
    mScore = 0.2 * Math.max(0, manski.ror_low);
  } else {
    mScore = Math.min(1.0, 0.2 + 0.55 * (Math.log(manski.ror_low) / Math.log(4.0)));
  }
  const p1 = clamp01(cumA >= 3 ? Math.max(eScore, mScore) : Math.min(0.35, Math.max(eScore, mScore)));

  // Pillar 2: Weber-Invariant Quarterly Reaction-Share Acceleration
  const validQ = quarters.filter((q) => q.a + q.b >= 10);
  let shareVel = 1.0;
  if (validQ.length >= 6) {
    let bestVel = 1.0;
    for (let idx = 4; idx < validQ.length; idx++) {
      const prevWin = validQ.slice(Math.max(0, idx - 8), idx);
      const currWin = validQ.slice(idx, Math.min(validQ.length, idx + 4));
      let pa = 0;
      let pb = 0;
      let ca = 0;
      let cb = 0;
      for (const x of prevWin) {
        pa += x.a;
        pb += x.b;
      }
      for (const x of currWin) {
        ca += x.a;
        cb += x.b;
      }
      if (pa >= 5 && ca >= 15 && pa + pb >= 100 && ca + cb >= 100) {
        const tPrev = makeTableFromCounts(pa, pb, 10, 1000);
        const tCurr = makeTableFromCounts(ca, cb, 10, 1000);
        const v = reactionShare(tCurr) / reactionShare(tPrev);
        if (v > bestVel) bestVel = v;
      }
    }
    shareVel = bestVel;
  }

  let p2: number;
  if (shareVel <= 1.15) {
    p2 = clamp01(0.15 * Math.max(0, shareVel - 0.5));
  } else {
    p2 = clamp01(0.25 + (0.48 * Math.log(shareVel)) / Math.log(2.6));
  }
  if (manski.ror_obs < 1.0) {
    p2 = Math.min(p2, 0.35);
  } else if (cumA < 150 && manski.ror_low < 1.0) {
    p2 = Math.min(p2, 0.55);
  }

  // Pillar 3: Clinical Severity Escalation
  const sevRatePair = cumA > 0 ? totSevPair / cumA : 0;
  const sevRateDrug = cumA + cumB > 0 ? totSevDrug / (cumA + cumB) : 0;
  let p3: number;
  if (cumA < 5 || manski.ror_obs < 1.2) {
    p3 = clamp01(0.3 * sevRatePair);
  } else {
    const excessSev = Math.max(0, sevRatePair - sevRateDrug);
    const rawP3 = 0.55 * sevRatePair + 0.65 * excessSev;
    const cred = Math.min(1.0, 0.5 + 0.5 * Math.min(1.0, (manski.ror_obs - 1.2) / 1.8));
    p3 = clamp01(rawP3 * cred);
  }

  // Pillar 4: Regulatory & ClinicalTrials Concordance
  let p4 = 0;
  if (class1Recalls >= 1) {
    p4 = Math.max(p4, Math.min(1.0, 0.84 + 0.05 * Math.min(3, class1Recalls)));
  } else if (class2Recalls >= 5) {
    p4 = Math.max(p4, 0.35);
  } else if (class2Recalls >= 1) {
    p4 = Math.max(p4, 0.2);
  }

  if (hasBoxedWarning) {
    p4 = Math.max(p4, manski.ror_low > 1.5 || ctSafetyTerminations >= 3 ? 0.62 : 0.38);
  }
  if (ctSafetyTerminations >= 5 && manski.ror_obs >= 1.0) {
    p4 = Math.max(p4, 0.76);
  } else if (ctSafetyTerminations >= 2) {
    p4 = Math.max(
      p4,
      manski.ror_low > 1.5 ? 0.74 : manski.ror_obs >= 1.0 ? 0.52 : 0.36
    );
  } else if (ctSafetyTerminations === 1) {
    p4 = Math.max(p4, manski.ror_obs >= 1.0 ? 0.42 : 0.25);
  }
  p4 = clamp01(p4);

  const pillars: PillarScores = {
    p1_disproportionality: roundTo(p1, 4),
    p2_acceleration: roundTo(p2, 4),
    p3_severity: roundTo(p3, 4),
    p4_concordance: roundTo(p4, 4),
  };

  const pTuple: [number, number, number, number] = [
    pillars.p1_disproportionality,
    pillars.p2_acceleration,
    pillars.p3_severity,
    pillars.p4_concordance,
  ];
  const scoreUnit = sipsInf(...pTuple);
  const score100 = roundTo(100 * scoreUnit, 1);
  const regime = classifyRegime(score100);

  const pillarEntries: [string, number][] = [
    ["disproportionality_eprocess", pillars.p1_disproportionality],
    ["notoriety_adjusted_acceleration", pillars.p2_acceleration],
    ["clinical_severity", pillars.p3_severity],
    ["regulatory_trial_concordance", pillars.p4_concordance],
  ];
  let dominant = pillarEntries[0][0];
  let domVal = pillarEntries[0][1];
  const pillarRegimes: Record<string, SafetyRegime> = {};
  for (const [k, v] of pillarEntries) {
    if (v > domVal) {
      domVal = v;
      dominant = k;
    }
    pillarRegimes[k] = classifyRegime(roundTo(100 * v, 1));
  }

  return {
    drug: drug.toUpperCase(),
    reaction: reaction.toUpperCase(),
    sips_score_0_100: score100,
    regime,
    dominant_pillar: dominant,
    pillars,
    pillar_regimes: pillarRegimes,
    ror_obs: roundTo(manski.ror_obs, 4),
    ror_low_gamma: roundTo(manski.ror_low, 4),
    ror_high_gamma: roundTo(manski.ror_high, 4),
    prr_obs: roundTo(manski.prr_obs, 4),
    prr_low_gamma: roundTo(manski.prr_low, 4),
    prr_high_gamma: roundTo(manski.prr_high, 4),
    gamma_star_ror_tau2: roundTo(manski.gamma_star_ror_tau2, 4),
    gamma_star_prr_tau2: roundTo(manski.gamma_star_prr_tau2, 4),
    gamma_star_prr_unity: roundTo(manski.gamma_star_prr_unity, 4),
    max_log_evalue: roundTo(eprocResult.max_log_wealth, 4),
    anytime_p_value: eprocResult.anytime_p_value,
    first_eprocess_quarter: eprocResult.first_signal_quarter,
    share_velocity_ratio: roundTo(shareVel, 4),
    severity_rate_pair: roundTo(sevRatePair, 4),
    severity_rate_drug: roundTo(sevRateDrug, 4),
    class1_recalls: class1Recalls,
    class2_recalls: class2Recalls,
    has_boxed_warning: hasBoxedWarning,
    ct_safety_terminations: ctSafetyTerminations,
    lp1_score_0_100: roundTo(100 * lpPowerMean(pTuple, [0.25, 0.25, 0.25, 0.25], 1.0), 1),
    lp2_score_0_100: roundTo(100 * lpPowerMean(pTuple, [0.25, 0.25, 0.25, 0.25], 2.0), 1),
  };
}

export async function sha256Hex(input: string): Promise<string> {
  const bytes = new TextEncoder().encode(input);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}
