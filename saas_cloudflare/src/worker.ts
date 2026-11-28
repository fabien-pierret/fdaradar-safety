/**
 * Cloudflare Worker Entrypoint — FDARadar Edge Auditor
 * Custom Domain: https://fda.wallstreetdebug.com
 */

import { CLIENT_BUNDLE_JS, LLMS_TXT } from "./generated/assets.ts";
import { getCohortBundle, runDrugAudit } from "./live/openfda.ts";
import { sha256Hex } from "./math/fdaradar.ts";
import { renderFDARadarHtml } from "./ui/template.ts";

export interface WorkerEnv {
  APP_VERSION?: string;
  HUB_URL?: string;
  AUDIT_URL?: string;
  EVOLVE_URL?: string;
  PROOF_URL?: string;
  STRIPE_PRO_MONTHLY_URL?: string;
  STRIPE_DESK_MONTHLY_URL?: string;
  GUMROAD_SUBSCRIBE_URL?: string;
  GITHUB_REPO_URL?: string;
  PAGES_URL?: string;
  ORCID_URL?: string;
}

const SECURITY_HEADERS: Record<string, string> = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
};

const STRICT_CSP =
  "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'";

const FAVICON_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#080b11"/><circle cx="32" cy="32" r="21" fill="none" stroke="#14b8a6" stroke-width="3.5"/><path d="M16 34h10l4-12 6 22 4-10h8" fill="none" stroke="#10b981" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

function jsonResponse(body: unknown, status = 200, cacheSec = 0): Response {
  const headers: Record<string, string> = {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    ...SECURITY_HEADERS,
  };
  if (cacheSec > 0) headers["Cache-Control"] = `public, max-age=${cacheSec}`;
  return new Response(JSON.stringify(body), { status, headers });
}

export default {
  async fetch(request: Request, env: WorkerEnv): Promise<Response> {
    const url = new URL(request.url);
    const path = url.pathname;

    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 204,
        headers: {
          "Access-Control-Allow-Origin": "*",
          "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
          "Access-Control-Allow-Headers": "Content-Type",
        },
      });
    }

    if (request.method === "GET" && (path === "/" || path === "/index.html")) {
      const html = renderFDARadarHtml({
        APP_VERSION: env.APP_VERSION ?? "0.1.0",
        HUB_URL: env.HUB_URL ?? "https://wallstreetdebug.com",
        AUDIT_URL: env.AUDIT_URL ?? "https://audit.wallstreetdebug.com",
        EVOLVE_URL: env.EVOLVE_URL ?? "https://evolve.wallstreetdebug.com",
        PROOF_URL: env.PROOF_URL ?? "https://proof.wallstreetdebug.com",
        STRIPE_PRO_MONTHLY_URL:
          env.STRIPE_PRO_MONTHLY_URL ?? "https://buy.stripe.com/00w00j4Mu3hn2Gk5pk5c401",
        STRIPE_DESK_MONTHLY_URL:
          env.STRIPE_DESK_MONTHLY_URL ?? "https://buy.stripe.com/6oUbJ192K4lrft67xs5c402",
        GUMROAD_SUBSCRIBE_URL:
          env.GUMROAD_SUBSCRIBE_URL ?? "https://fabienpierret.gumroad.com/subscribe",
        GITHUB_REPO_URL:
          env.GITHUB_REPO_URL ?? "https://github.com/fabien-pierret/fdaradar-safety",
        PAGES_URL: env.PAGES_URL ?? "https://fabien-pierret.github.io/fdaradar-safety/",
        ORCID_URL: env.ORCID_URL ?? "https://orcid.org/0009-0001-1223-2170",
      });
      return new Response(html, {
        status: 200,
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Content-Security-Policy": STRICT_CSP,
          ...SECURITY_HEADERS,
        },
      });
    }

    if (request.method === "GET" && path === "/app.js") {
      return new Response(CLIENT_BUNDLE_JS, {
        status: 200,
        headers: {
          "Content-Type": "application/javascript; charset=utf-8",
          "Cache-Control": "public, max-age=300",
          ...SECURITY_HEADERS,
        },
      });
    }

    if (request.method === "GET" && path === "/favicon.svg") {
      return new Response(FAVICON_SVG, {
        status: 200,
        headers: {
          "Content-Type": "image/svg+xml; charset=utf-8",
          "Cache-Control": "public, max-age=86400",
          ...SECURITY_HEADERS,
        },
      });
    }

    if (request.method === "GET" && path === "/llms.txt") {
      return new Response(LLMS_TXT, {
        status: 200,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          ...SECURITY_HEADERS,
        },
      });
    }

    if (request.method === "GET" && path === "/robots.txt") {
      return new Response(
        "User-agent: *\nAllow: /\n# AI context: https://fda.wallstreetdebug.com/llms.txt\n",
        {
          status: 200,
          headers: { "Content-Type": "text/plain; charset=utf-8", ...SECURITY_HEADERS },
        }
      );
    }

    if (request.method === "GET" && path === "/api/health") {
      const bundle = getCohortBundle();
      return jsonResponse({
        service: "fdaradar-auditor",
        domain: "fda.wallstreetdebug.com",
        version: env.APP_VERSION ?? "0.1.0",
        status: "ok",
        author: "Fabien Pierret",
        orcid: "0009-0001-1223-2170",
        lean4_certificate: {
          toolchain: "leanprover/lean4:v4.36.0",
          public_theorems: 48,
          total_kernel_theorems: 476,
          sorry_count: 0,
          axioms: ["propext", "Classical.choice", "Quot.sound"],
          sha256: "673d3530193b1e7ee60df976bf8c6427fa1347dd0d1e724216983c5b518662df",
        },
        benchmark_summary: bundle.summary,
      });
    }

    if (request.method === "GET" && path === "/api/cohort") {
      const bundle = getCohortBundle();
      const items = bundle.cohort.map((c) => ({
        id: c.id,
        drug: c.drug,
        brand: c.brand,
        reaction: c.reaction,
        role: c.role,
        event_type: c.event_type,
        event_date: c.event_date,
        event_quarter: c.event_quarter,
        eval_end_quarter: c.eval_end_quarter,
        therapeutic_class: c.therapeutic_class,
        fdaradar_lead_q: c.fdaradar_lead_q,
      }));
      return jsonResponse({ summary: bundle.summary, count: items.length, cohort: items }, 200, 300);
    }

    if (request.method === "GET" && path === "/api/audit") {
      const drug = url.searchParams.get("drug") ?? "";
      const reaction = url.searchParams.get("reaction");
      const gammaRaw = url.searchParams.get("gamma");
      const alphaRaw = url.searchParams.get("alpha");
      const forceLive = url.searchParams.get("live") === "1";

      if (!drug.trim()) {
        return jsonResponse({ error: "Missing required query parameter: ?drug=<NAME>" }, 400);
      }
      try {
        const result = await runDrugAudit({
          drug,
          reaction,
          gamma: gammaRaw ? Number(gammaRaw) : 1.5,
          alpha: alphaRaw ? Number(alphaRaw) : 0.05,
          forceLive,
        });
        const receipt = await sha256Hex(
          JSON.stringify({
            drug: result.audit.drug,
            reaction: result.audit.reaction,
            sips: result.audit.sips_score_0_100,
            gamma: result.gamma,
            max_log_e: result.audit.max_log_evalue,
            totals: result.totals,
          })
        );
        return jsonResponse({ ...result, receipt_sha256: receipt }, 200, forceLive ? 0 : 120);
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        return jsonResponse({ error: msg }, 404);
      }
    }

    return jsonResponse({ error: "Not found", path }, 404);
  },
};
