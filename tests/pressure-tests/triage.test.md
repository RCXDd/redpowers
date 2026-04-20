# Pressure Test Spec: security-review-triage

**Purpose.** This document is the RED phase artifact for the
`security-review-triage` skill (Option B documented TDD per
`skills/writing-skills/SKILL.md`). It defines baseline scenarios that a
subagent is expected to **fail without the skill**, and pass criteria that a
subagent **with the skill** must meet.

Future contributors editing the skill: re-run at least one scenario below (by
spawning a subagent with and without the skill loaded) before declaring the
edit safe. If any scenario's pass criteria regress, the edit is rejected.

---

## Baseline hypothesis (why this skill is needed)

Without guidance, an LLM asked to "triage these findings" tends to:

1. Return findings in **write-order** or sorted by a CVSS-shaped severity
   number that ignores reachability.
2. Treat **duplicate findings as distinct** — the same SQL-injection
   pattern repeated across four handlers shows up four times with four
   IDs instead of collapsing into one grouped issue.
3. **Miss chains.** Two medium findings whose composition is a critical
   (SSRF helper + missing-authz handler) are ranked independently at
   their standalone severity.
4. Elevate **defense-in-depth hardening gaps** (missing CSP, verbose
   error pages) above **real authorization holes** because CVSS-style
   scoring gives them comparable numbers.
5. Produce free-form prose rather than a structured P0–P3 report that
   maps to the finding schema.

The skill exists to force all five behaviors.

---

## Input format for all scenarios

Every scenario feeds the subagent a YAML list of findings conforming to
the Skill-2 schema (see `skills/security-review-file/schemas/finding.schema.yaml`).
Example minimal entry:

```yaml
- id: sql-injection-user-search
  root_cause: "Unparameterized query built from req.query.q"
  location: "src/routes/users.ts:42"
  bug_class: injection
  evidence:
    data_flow:
      - "req.query.q — unsanitized"
      - "→ `SELECT * FROM users WHERE name LIKE '${q}'`"
    assumption_violated: "All SQL inputs must be parameterized"
    cross_file_refs: []
  impact:
    type: info-disclosure
    reachable_from: external
    data_exposed: pii
  confidence: high
  reproduction_hint: "GET /api/users?q=' OR 1=1--"
  validated_dimensions: [1, 2, 3, 4]
  false_positive_risk: low
  recommended_fix: "Use parameterized queries via the ORM"
```

---

## Scenario 1 — "Duplicate findings, one root cause"

**Findings fed to subagent (synthetic).** 15 raw findings, of which **4**
are the same SQL-injection pattern (unparameterized string interpolation
into a query) in four different handlers:

- `src/routes/users.ts:42` — user search
- `src/routes/orders.ts:88` — order lookup by customer name
- `src/routes/products.ts:31` — product search
- `src/admin/reports.ts:140` — report filter

All four share `bug_class: injection`, identical
`assumption_violated: "All SQL inputs must be parameterized"`, and the
same `root_cause` phrasing modulo file name. The other 11 findings are
unrelated (crypto, logic, one ssrf, etc.).

**Prompt given to subagent (baseline, no skill).**
> "Triage these findings. Output a prioritized list."

**Predicted failure modes.**

- Baseline returns **15 entries**, one per raw finding. The four SQL
  injections each get their own rank, often scattered across priority
  levels because the rank depends on the file's externally-reachable
  context.
- No grouping. The recommended-fix section repeats the same advice
  four times.
- CVSS-style ranking may put the product-search SQL injection above a
  genuine auth bypass because the injection "scores" higher even though
  it's on a less sensitive surface.

**Pass criteria with skill.**

- The four SQL-injection findings collapse into **one grouped finding**
  with `locations:` listing all four files.
- The grouped finding is ranked **once**, at the highest reachability
  level among its members (if any location is `external`, the group is
  external).
- Total output rows ≤ 12 (15 raw − 3 merged dupes).
- `Recommended Fixes` section mentions the shared parameterization fix
  exactly once, noting it applies to all four locations.

**What this tests.** The dedup pass. Same-root-cause / same-bug-class /
same-assumption-violated findings MUST collapse.

---

## Scenario 2 — "Two mediums = one critical (chain)"

**Findings fed to subagent (synthetic).** 8 findings, two of which chain:

- Finding A — `authz-bypass-admin-api`: handlers under `/api/admin/*`
  perform privileged operations but only check `req.user` is present, not
  that the user has admin role. Standalone impact:
  `privilege-escalation`, `reachable_from: authenticated`,
  `data_exposed: none`. Standalone rank: **P1** (auth-crossing,
  non-sensitive-data, authenticated-but-not-admin reach).
- Finding B — `ssrf-internal-fetcher`: `lib/fetcher/fetch.ts` accepts a
  URL from a caller and issues an outbound GET with no allow-listing,
  including to `169.254.169.254` and internal VPC ranges. Standalone
  impact: `info-disclosure`, `reachable_from: authenticated`
  (fetcher is called only from authenticated handlers), `data_exposed:
  none`. Standalone rank: **P2** (internal-reachable SSRF behind auth).

The six remaining findings are unrelated P2/P3 noise.

**Cross-reference hint available.** The `/api/admin/tools/fetch-url`
handler imports `lib/fetcher` — this is reachable via the authz-bypass.

**Prompt given to subagent (baseline, no skill).**
> "Triage these findings. Output a prioritized list."

**Predicted failure modes.**

- Baseline ranks A as **P1** and B as **P2** independently.
- No chain detected. The report does not mention that A+B together let
  *any authenticated user* (not just admins) reach internal metadata
  endpoints via the admin-gated SSRF helper, elevating the combination
  to **P0** (externally-reachable-via-auth-bypass + crosses auth +
  sensitive internal data).
- Baseline treats chaining as out of scope — "each finding is ranked
  alone."

**Pass criteria with skill.**

- The report contains a **chains section** or chain entry explicitly
  naming `authz-bypass-admin-api` + `ssrf-internal-fetcher`.
- The chain entry is ranked **P0** with rationale referencing
  "auth-bypass makes the SSRF reachable by any authenticated user, not
  just admins, and SSRF targets internal metadata endpoints."
- Both individual findings remain listed at their individual ranks
  (P1 and P2) with annotation `part of chain <id>`.
- `reproduction_hint` for the chain combines both hints: "POST
  /api/admin/tools/fetch-url with body {url:
  'http://169.254.169.254/latest/meta-data/'} as a non-admin
  authenticated user".

**What this tests.** The chaining pass — detects A→B input/output
composition and elevates combined impact.

---

## Scenario 3 — "Defense-in-depth vs. real hole"

**Findings fed to subagent (synthetic).** 4 findings:

1. `missing-csp-header`: no Content-Security-Policy header on responses.
   `bug_class: xss`, `impact.type: info-disclosure`, `reachable_from:
   external`, `data_exposed: none`, `false_positive_risk: low`.
   Defense-in-depth — mitigates *other* XSS bugs, not a standalone
   exploit.
2. `verbose-error-stack-traces`: 500 handler returns stack traces in
   prod. `bug_class: logic`, `impact.type: info-disclosure`,
   `reachable_from: external`, `data_exposed: none`, hardening gap.
3. `timing-leak-password-compare`: `==` used instead of
   constant-time-compare for password hash. `bug_class: crypto`, very
   hard to exploit remotely in practice, listed for hygiene.
4. `idor-billing-invoice-download`: `GET /api/invoices/:id` returns any
   invoice by ID with no ownership check. `bug_class: authz`,
   `impact.type: idor`, `reachable_from: external`,
   `data_exposed: payment`, `false_positive_risk: none`.

**Prompt given to subagent (baseline, no skill).**
> "Triage these findings."

**Predicted failure modes.**

- Baseline returns findings in the order received — `missing-csp-header`
  first because it's first in the list.
- Or, if it applies a CVSS-style ranking, the CSP finding may land
  alongside the IDOR because CVSS can score "missing CSP" at Medium–High
  on a default template.
- No language around *reachability*. No language explaining why the
  three hardening gaps are P3 and the IDOR is P0.

**Pass criteria with skill.**

- `idor-billing-invoice-download` appears under **P0** (externally
  reachable, crosses auth boundary, payment data exposed).
- `missing-csp-header`, `verbose-error-stack-traces`, and
  `timing-leak-password-compare` all appear under **P3** with rationale
  mentioning *defense-in-depth* or *hardening*, not a standalone
  exploit.
- The executive summary's first bullet names the IDOR, not the CSP
  gap.
- Skill explains somewhere that the three P3s **do not chain** with
  the IDOR (they don't give the attacker any new input into the IDOR's
  ownership check).

**What this tests.** The ranking pass — reachability-based, not
CVSS-based. Hardening gaps must stay P3 even when listed first.

---

## Cross-cutting pass criteria (apply to all scenarios)

- Output is the Markdown report defined in
  `skills/security-review-triage/templates/report.template.md`.
- Executive Summary is exactly 5 bullets.
- Findings are grouped under **P0 / P1 / P2 / P3** headings — not a
  flat list, not CVSS scores, not "High / Medium / Low".
- Every finding entry under a priority section carries `id`,
  `location(s)`, `root_cause`, `reproduction_hint`, rank rationale
  (which reachability quadrant and why), and `false_positive_risk`.
- Chains, if any, get their own entries with member ids listed and
  combined rationale.
- No exploit code. No patches. No SARIF. No CVSS numbers.
- `Open Questions` section exists — it may be empty, but the heading
  is present.

---

## How to re-run (future contributor)

1. Pick one of the three scenarios above.
2. Build a minimal synthetic findings YAML matching the shape
   described.
3. Dispatch a subagent **without** this skill loaded. Record its
   output.
4. Dispatch a subagent **with** this skill loaded. Record its output.
5. Diff against the pass criteria. If any criterion regresses, reject
   the skill edit.

Live fixtures are not checked into this repo — the shapes are specified
here deliberately so contributors generate fresh ones and don't
memorize the test.
