#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEAN_FILE="${SCRIPT_DIR}/FDARadarCore.lean"
LEAN_BIN="${LEAN_BIN:-/opt/homebrew/bin/lean}"

echo "=== FDARadar Hardened Lean 4 Formal Verification & Kernel Axiom Audit ==="
echo "Toolchain: $("${LEAN_BIN}" --version)"
echo "Target:    ${LEAN_FILE}"

TMP_AUDIT="$(mktemp -d)"
trap 'rm -rf "${TMP_AUDIT}"' EXIT

# 1. Hardened static hygiene pre-check (char-literal & nested-comment aware; zero metaprogramming/smuggling)
python3 - "${LEAN_FILE}" > "${TMP_AUDIT}/public_thms.txt" <<'PY'
import re, sys

src = open(sys.argv[1], encoding="utf-8").read()
out = []
i, n, depth, in_str = 0, len(src), 0, False
while i < n:
    ch = src[i]
    if depth == 0 and not in_str:
        if src[i:i+2] == "--":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if src[i:i+2] == "/-":
            depth = 1
            i += 2
            continue
        if ch == "'" and i + 2 < n:
            if src[i+1] == "\\" and i + 3 < n and src[i+3] == "'":
                out.append("''")
                i += 4
                continue
            elif src[i+1] != "'" and src[i+2] == "'":
                out.append("''")
                i += 3
                continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        out.append(ch)
        i += 1
    elif in_str:
        out.append(ch)
        if ch == "\\" and i + 1 < n:
            out.append(src[i+1])
            i += 2
            continue
        if ch == '"':
            in_str = False
        i += 1
    else:
        if src[i:i+2] == "/-":
            depth += 1
            i += 2
        elif src[i:i+2] == "-/":
            depth -= 1
            i += 2
        else:
            if ch == "\n":
                out.append("\n")
            i += 1

code = "".join(out)
standalone_print_re = re.compile(r"^\s*#print\s+axioms\s+[A-Za-z_][A-Za-z0-9_'\.]*\s*$")
code_no_print = "\n".join(
    line for line in code.splitlines() if not standalone_print_re.match(line)
)
code_masked = re.sub(r'"(?:\\.|[^"\\])*"', '""', code_no_print)

forbidden = re.findall(
    r"(?:\b(?:sorry|admit|sorryAx|native_decide|axiom|implemented_by|extern|unsafe|"
    r"Lean\.trustCompiler|Lean\.ofReduceBool|Lean\.ofReduceNat|debug\.skipKernelTC|"
    r"run_cmd|run_meta|elab|elab_rules|macro|macro_rules|syntax|initialize|builtin_initialize|"
    r"import|set_option|variable|include)\b|#(?:eval|check|reduce|guard_msgs)\b|«)",
    code_masked,
)
if forbidden:
    print(f"FAIL: Forbidden Lean tokens detected: {sorted(set(forbidden))}", file=sys.stderr)
    sys.exit(1)

decl_re = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*(?P<mods>(?:(?:private|protected|noncomputable|scoped|local)\s+)*)"
    r"(?P<kind>theorem|lemma|namespace|section|mutual|end)\b(?:\s+(?P<name>[A-Za-z_][A-Za-z0-9_'\.]*))?"
)
scope = []
pub = []
for line in code_no_print.splitlines():
    m = decl_re.match(line)
    if not m:
        continue
    kind = m.group("kind")
    raw_name = (m.group("name") or "").strip()
    if kind == "namespace" and raw_name:
        scope.append(("namespace", raw_name))
    elif kind == "section":
        scope.append(("section", raw_name))
    elif kind == "mutual":
        scope.append(("mutual", ""))
    elif kind == "end":
        if raw_name and any(nm == raw_name for _, nm in scope):
            while scope:
                _, popped = scope.pop()
                if popped == raw_name:
                    break
        elif scope:
            scope.pop()
    elif kind in ("theorem", "lemma") and raw_name:
        mods = set(m.group("mods").split())
        if "private" not in mods:
            ns = ".".join(nm for sk, nm in scope if sk == "namespace" and nm)
            pub.append(f"{ns}.{raw_name}" if ns else raw_name)
if not pub:
    print("FAIL: No public theorems found!", file=sys.stderr)
    sys.exit(1)
print("\n".join(pub))
PY
PUBLIC_THMS="$(cat "${TMP_AUDIT}/public_thms.txt")"
echo "Static hygiene: PASS (0 sorry/admit/native_decide/axiom/unsafe/metaprogramming/variable/import)"

# 2. Compile with Lean 4 kernel & capture ALL output (fail-closed on ANY error or warning)
if ! OUTPUT="$("${LEAN_BIN}" "${LEAN_FILE}" 2>&1)"; then
  echo "${OUTPUT}"
  echo "FAIL: Lean 4 kernel type-checking failed!" >&2
  exit 1
fi

# 3. Strict anchored full-line audit of EVERY stdout line (zero spoofing, zero warnings, zero duplicates)
python3 - "${OUTPUT}" "${PUBLIC_THMS}" <<'PY'
import re, sys

output = sys.argv[1]
public_theorems = [x.strip() for x in sys.argv[2].splitlines() if x.strip()]
allowed = {"propext", "Classical.choice", "Quot.sound"}

joined = re.sub(r",\s*\n\s*", ", ", output)
joined = re.sub(r"depends on axioms:\s*\n\s*\[", "depends on axioms: [", joined)

dep_re = re.compile(r"^'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]$")
zero_re = re.compile(r"^'([^']+)'\s+does not depend on any axioms$")

parsed = {}
for raw_line in joined.splitlines():
    s = raw_line.strip()
    if not s:
        continue
    m = dep_re.match(s)
    m0 = zero_re.match(s)
    if m:
        thm = m.group(1).strip()
        if thm in parsed:
            print(f"FAIL: Duplicate #print axioms line for '{thm}'", file=sys.stderr)
            sys.exit(1)
        used = {x.strip() for x in m.group(2).split(",") if x.strip()}
        bad = used - allowed
        if bad:
            print(f"FAIL: Disallowed kernel axioms {bad} in '{thm}': {s}", file=sys.stderr)
            sys.exit(1)
        parsed[thm] = sorted(used)
    elif m0:
        thm = m0.group(1).strip()
        if thm in parsed:
            print(f"FAIL: Duplicate #print axioms line for '{thm}'", file=sys.stderr)
            sys.exit(1)
        parsed[thm] = []
    else:
        print(f"FAIL: Unexpected non-axiom output/warning from Lean (fail-closed): {s}", file=sys.stderr)
        sys.exit(1)

missing = [thm for thm in public_theorems if thm not in parsed]
extra = [thm for thm in parsed if thm not in public_theorems]
if missing:
    print(f"FAIL: Public theorems missing from #print axioms: {missing}", file=sys.stderr)
    sys.exit(1)
if extra:
    print(f"FAIL: Unexpected #print axioms entries: {extra}", file=sys.stderr)
    sys.exit(1)

print(f"Anchored stdout audit: PASS ({len(parsed)}/{len(public_theorems)} exact unique #print axioms lines, 0 warnings)")
PY

# 4. Independent Kernel Environment Audit (compile to temporary .olean & inspect EVERY FDARadar theorem directly via Lean.collectAxioms)
"${LEAN_BIN}" -o "${TMP_AUDIT}/FDARadarCore.olean" "${LEAN_FILE}" >/dev/null
cat <<'LEAN' > "${TMP_AUDIT}/AuditDriver.lean"
import Lean
import FDARadarCore

open Lean

#eval show CoreM Unit from do
  let env ← getEnv
  let allowed : List Name := [`propext, `Classical.choice, `Quot.sound]
  let mut count : Nat := 0
  for (nm, ci) in env.constants.map₁.toList do
    if nm.getRoot == `FDARadar then
      match ci with
      | .thmInfo _ =>
          let axioms ← Lean.collectAxioms nm
          for ax in axioms do
            if !allowed.contains ax then
              throwError s!"FAIL: Theorem {nm} uses disallowed axiom {ax}"
          count := count + 1
      | .axiomInfo _ =>
          throwError s!"FAIL: Custom axiom {nm} declared in FDARadar namespace"
      | .opaqueInfo _ =>
          throwError s!"FAIL: Opaque constant {nm} declared in FDARadar namespace"
      | _ => pure ()
  IO.println s!"Kernel Environment Audit: PASS ({count} total FDARadar theorems including private lemmas verified via Lean.collectAxioms; 0 custom axioms, 0 sorryAx)"
LEAN
LEAN_PATH="${TMP_AUDIT}:${LEAN_PATH:-}" "${LEAN_BIN}" "${TMP_AUDIT}/AuditDriver.lean"
echo "=== ALL CHECKS PASSED (0 sorry, 0 warnings, standard axioms ONLY) ==="
