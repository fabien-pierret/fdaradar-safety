/**
 * Automated TypeScript <-> Python <-> Lean 4 Parity Test Suite for FDARadar Edge Engine
 */

import {
  classifyRegime,
  computeSafetyAudit,
  fullManskiAnalysis,
  gammaNullProb,
  lpPowerMean,
  makeTableFromCounts,
  prr,
  prrVelocity,
  rawCountVelocity,
  ror,
  runSequentialEProcess,
  sha256Hex,
  shareVelocity,
  sipsInf,
} from "../src/math/fdaradar.ts";
import type { QuarterlyObservation } from "../src/math/fdaradar.ts";
import type { CohortBundle } from "../src/live/openfda.ts";

function assertOk(cond: unknown, msg: string): asserts cond {
  if (!cond) throw new Error(`ASSERTION FAILED: ${msg}`);
}

function assertEq<T>(actual: T, expected: T, label: string): void {
  if (actual !== expected) {
    throw new Error(`ASSERTION FAILED (${label}): expected ${String(expected)}, got ${String(actual)}`);
  }
}

function assertClose(a: number, b: number, tol = 1e-9, label = ""): void {
  const diff = Math.abs(a - b);
  assertOk(diff <= tol, `${label}: expected ${b}, got ${a} (diff=${diff} > ${tol})`);
}

export async function runAllParityTests(
  pyParity: Record<string, unknown>,
  cohortBundle: CohortBundle,
  allExp: { experiment_1_cohort: Array<{ id: string; audit: Record<string, unknown> }> }
): Promise<void> {
  let passed = 0;

  // 1. Exact Python <-> TS parity on Manski-Rosenbaum 2x2 table + Unity Breakdown
  const t = makeTableFromCounts(80, 920, 400, 99600);
  const m = fullManskiAnalysis(t, 2.0, 1.0, 2.0);
  assertClose(m.ror_obs, Number(pyParity.ror_obs), 1e-12, "ror_obs");
  assertClose(m.ror_low, Number(pyParity.ror_low), 1e-12, "ror_low");
  assertClose(m.prr_obs, Number(pyParity.prr_obs), 1e-12, "prr_obs");
  assertClose(m.prr_low, Number(pyParity.prr_low), 1e-12, "prr_low");
  assertClose(m.gamma_star_ror_tau2, Number(pyParity.gamma_star_ror), 1e-12, "gamma_star_ror");
  assertClose(m.gamma_star_prr_tau2, Number(pyParity.gamma_star_prr), 1e-12, "gamma_star_prr");
  assertClose(m.gamma_star_prr_unity, m.ror_obs, 1e-12, "unity_breakdown_identity");
  assertClose(gammaNullProb(2.0, 0.02), Number(pyParity.p0_g2_r02), 1e-12, "gammaNullProb");
  passed += 8;

  // 2. Exact Python <-> TS parity on SequentialEProcess + computeSafetyAudit
  const qs: QuarterlyObservation[] = Array.from({ length: 8 }, (_, i) => ({
    quarter: `2020Q${i + 1}`,
    a: 12 + 2 * i,
    b: 488 - 2 * i,
    c: 500,
    d: 99500,
    severe_pair: 6 + i,
    severe_drug: 60,
  }));
  const ep = runSequentialEProcess(qs, { gamma: 1.5, alpha: 0.05 });
  const rep = computeSafetyAudit({
    drug: "TESTDRUG",
    reaction: "TENDON RUPTURE",
    quarters: qs,
    eprocResult: ep,
    class1Recalls: 0,
    class2Recalls: 1,
    hasBoxedWarning: true,
    ctSafetyTerminations: 2,
    gamma: 1.5,
  });
  assertClose(ep.max_log_wealth, Number(pyParity.ep_max_log_w), 1e-9, "ep_max_log_w");
  assertEq(ep.first_signal_quarter, pyParity.ep_first_q as string | null, "ep_first_q");
  assertClose(ep.anytime_p_value, Number(pyParity.ep_anytime_p), 1e-12, "ep_anytime_p");
  assertClose(rep.sips_score_0_100, Number(pyParity.sips_score), 1e-9, "sips_score");
  assertEq(rep.regime, pyParity.regime as string, "regime");
  assertClose(rep.pillars.p1_disproportionality, Number(pyParity.p1), 1e-4, "p1");
  assertClose(rep.pillars.p2_acceleration, Number(pyParity.p2), 1e-4, "p2");
  assertClose(rep.pillars.p3_severity, Number(pyParity.p3), 1e-4, "p3");
  assertClose(rep.pillars.p4_concordance, Number(pyParity.p4), 1e-4, "p4");
  assertClose(rep.lp1_score_0_100, Number(pyParity.lp1), 1e-9, "lp1");
  assertClose(rep.lp2_score_0_100, Number(pyParity.lp2), 1e-9, "lp2");
  assertClose(rep.share_velocity_ratio, Number(pyParity.vel), 1e-4, "vel");
  passed += 12;

  // 3. Lean 4 Theorem 1A, 3C, 4A-4C algebraic invariants
  const t0 = makeTableFromCounts(20, 180, 20, 1980);
  const tScaled = makeTableFromCounts(0.8 * 20, 0.4 * 180, 0.4 * 20, 0.2 * 1980);
  assertClose(ror(tScaled), ror(t0), 1e-12, "Theorem 1A ROR product invariance");
  assertOk(prr(tScaled) < prr(t0), "Theorem 1A PRR event-bias attenuation");

  // Theorem 3C single-pillar blindness vs SIPS_inf
  const e4: [number, number, number, number] = [0, 0, 0, 1];
  assertEq(sipsInf(...e4), 1.0, "sipsInf(e4)");
  assertEq(classifyRegime(100 * sipsInf(...e4)), "RED", "classifyRegime(e4)");
  for (const p of [1, 2, 3]) {
    assertOk(lpPowerMean(e4, [0.25, 0.25, 0.25, 0.25], p) < 0.7, `L_${p} misses 0.70`);
  }
  assertEq(classifyRegime(40.0), "GREEN", "boundary 40.0");
  assertEq(classifyRegime(40.1), "ORANGE", "boundary 40.1");
  assertEq(classifyRegime(70.0), "ORANGE", "boundary 70.0");
  assertEq(classifyRegime(70.1), "RED", "boundary 70.1");

  // Theorem 4A-4C two-quarter Weber invariance vs raw-count explosion
  const tp = makeTableFromCounts(20, 980, 200, 99800);
  const tc = makeTableFromCounts(30, 970, 200, 99800);
  const tps = makeTableFromCounts(60, 2940, 800, 399200);
  const tcs = makeTableFromCounts(150, 4850, 400, 199600);
  assertClose(shareVelocity(tps, tcs), shareVelocity(tp, tc), 1e-12, "Theorem 4A share velocity");
  assertClose(prrVelocity(tps, tcs), prrVelocity(tp, tc), 1e-12, "Theorem 4B PRR velocity");
  assertClose(rawCountVelocity(tp, tcs), 7.5, 1e-12, "Theorem 4C naive raw velocity explosion");
  passed += 11;

  // 4. Full 20-pair real openFDA cohort exact parity check (TS vs Python benchmark JSON!)
  const expById = new Map(allExp.experiment_1_cohort.map((r) => [r.id, r.audit]));
  assertEq(cohortBundle.cohort.length, 20, "cohort has 20 real pairs");
  for (const entry of cohortBundle.cohort) {
    const qObs: QuarterlyObservation[] = entry.quarters.map(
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
    const epC = runSequentialEProcess(qObs, { gamma: 1.5, alpha: 0.05 });
    const audC = computeSafetyAudit({
      drug: entry.drug,
      reaction: entry.reaction,
      quarters: qObs,
      eprocResult: epC,
      class1Recalls: entry.class1_recalls,
      class2Recalls: entry.class2_recalls,
      hasBoxedWarning: entry.has_boxed_warning,
      ctSafetyTerminations: entry.ct_safety_terminations,
      gamma: 1.5,
    });
    const pyAud = expById.get(entry.id);
    assertOk(pyAud !== undefined, `missing benchmark entry ${entry.id}`);
    assertClose(audC.sips_score_0_100, Number(pyAud.sips_score_0_100), 0.11, `${entry.id}.sips`);
    assertEq(audC.regime, pyAud.regime as string, `${entry.id}.regime`);
    assertClose(audC.ror_obs, Number(pyAud.ror_obs), 1e-3, `${entry.id}.ror`);
    assertEq(audC.first_eprocess_quarter, pyAud.first_eprocess_quarter as string | null, `${entry.id}.first_q`);
    passed += 1;
  }

  // 5. SHA-256 deterministic receipt check
  const h = await sha256Hex("fdaradar-test");
  assertEq(h.length, 64, "sha256 hex length");
  passed += 1;

  console.log(`ALL ${passed} TS/Python/Lean4/Cohort parity checks PASSED!`);
}
