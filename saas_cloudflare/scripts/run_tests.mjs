import { build } from "esbuild";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const rootDir = path.resolve(import.meta.dirname, "..");
const bundlePath = path.resolve(rootDir, "../data/cohort_edge_bundle.json");
const resultsPath = path.resolve(rootDir, "../sim/results/all_experiments.json");
const tmpOut = path.join(os.tmpdir(), `fdaradar_verify_math_${Date.now()}.mjs`);

try {
  await build({
    entryPoints: [path.join(rootDir, "tests/verify_math.ts")],
    bundle: true,
    format: "esm",
    platform: "node",
    outfile: tmpOut,
  });

  // Cross-check deterministic Python fdaradar outputs against TypeScript engine
  const pyParityRaw = execFileSync(
    "python3",
    [
      "-c",
      `import json
from fdaradar import ContingencyTable, QuarterlyObservation, SequentialEProcess, compute_safety_audit, full_manski_analysis, gamma_null_prob, lp_power_mean, prr_velocity, raw_count_velocity, share_velocity, sips_inf
t = ContingencyTable(80, 920, 400, 99600)
m = full_manski_analysis(t, gamma1=2.0, gamma0=1.0, tau=2.0)
qs = [QuarterlyObservation(f"2020Q{i+1}", a=12 + 2*i, b=488 - 2*i, c=500, d=99500, severe_pair=6+i, severe_drug=60) for i in range(8)]
ep = SequentialEProcess(gamma=1.5, alpha=0.05).run(qs)
rep = compute_safety_audit("TESTDRUG", "TENDON RUPTURE", qs, ep, class1_recalls=0, class2_recalls=1, has_boxed_warning=True, ct_safety_terminations=2, gamma=1.5)
print(json.dumps({
  "ror_obs": m.ror_obs,
  "ror_low": m.ror_low,
  "prr_obs": m.prr_obs,
  "prr_low": m.prr_low,
  "gamma_star_ror": m.gamma_star_ror_tau2,
  "gamma_star_prr": m.gamma_star_prr_tau2,
  "gamma_star_unity": m.gamma_star_prr_unity,
  "p0_g2_r02": gamma_null_prob(2.0, 0.02),
  "ep_max_log_w": ep.max_log_wealth,
  "ep_first_q": ep.first_signal_quarter,
  "ep_anytime_p": ep.anytime_p_value,
  "sips_score": rep.sips_score_0_100,
  "regime": rep.regime,
  "p1": rep.pillars.p1_disproportionality,
  "p2": rep.pillars.p2_acceleration,
  "p3": rep.pillars.p3_severity,
  "p4": rep.pillars.p4_concordance,
  "lp1": rep.lp1_score_0_100,
  "lp2": rep.lp2_score_0_100,
  "vel": rep.share_velocity_ratio,
}))`,
    ],
    { encoding: "utf8" }
  ).trim();

  const pyParity = JSON.parse(pyParityRaw);
  const cohortBundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const allExp = JSON.parse(fs.readFileSync(resultsPath, "utf8"));
  const mod = await import(pathToFileURL(tmpOut).href);
  await mod.runAllParityTests(pyParity, cohortBundle, allExp);
} finally {
  if (fs.existsSync(tmpOut)) fs.unlinkSync(tmpOut);
}
