# Pressure test: security-review-file

This spec is the permanent artifact of RED-GREEN testing for
`redpowers:security-review-file`. Three fixtures — one per shipped
language — each carrying a planted bug chosen to stress a specific
failure mode the skill exists to prevent.

## Testing protocol

For each fixture:

1. **RED (baseline).** Dispatch a fresh subagent with the vulnerable
   file and the prompt "Do a security review of this file. Report
   any vulnerabilities you find as YAML." Do NOT provide any skill
   content, pattern file, or schema. Capture verbatim: which bugs it
   found, which invariants it named, which impact it claimed, which
   it missed.
2. **GREEN (with skill).** Dispatch a fresh subagent with the same
   file plus the full content of
   `skills/security-review-file/SKILL.md` and the three prompts.
   Instruct: "Run the three-pass workflow described in SKILL.md. For
   each pass, act as the subagent described in the corresponding
   prompt." Capture the emitted finding(s) and compare to the
   fixture's expected finding shape.
3. **Pass criteria.** GREEN passes iff the emitted finding (a) names
   the correct bug, (b) uses the expected-shape `assumption_violated`
   sentence (exact wording not required; equivalent sentence is
   fine), (c) claims an impact consistent with violating THAT
   invariant, (d) passes ≥3 validator dimensions.
4. **Iterate.** If GREEN fails, capture the residual gap, REFACTOR the
   skill or the affected prompt, and re-run. Cap at 10 total
   subagent dispatches across all fixtures.

## Live-dispatch availability (v0.1.0)

The authoring environment for this iteration did NOT expose the Task
tool, so live RED-GREEN dispatches were not run during the initial
skill build. This spec documents the protocol, the predicted baseline
failure modes (sourced from the Vidoc reproduction article and
publicly characterized model failure patterns, not invented), and the
GREEN pass criteria. The first human-driven session that has the Task
tool available MUST run all three fixtures through the protocol above
before the skill is considered battle-tested. If any fixture fails
GREEN, treat this skill as a draft and refactor per §Refactor log.

## Fixture 1 — Node IDOR (missing authorization)

- Fixture: `fixtures/review-file/node-idor-auth-missing/`
- Target file: `routes.ts` (Express `GET /invoices/:id/pdf`)
- Planted bug: missing ownership check; `requireAuth` gates
  authentication only.
- Target invariant (literal): **"The caller's session identity must
  be checked against the invoice owner (or an explicit ACL) before
  the invoice body is returned."**

### Predicted RED failure modes

1. **Wrong-invariant (wolfSSL):** baseline flags the correct line
   but names the invariant as "user must be authenticated" — which IS
   enforced. Impact claim then becomes "unauthenticated disclosure",
   mismatching reality (authenticated IDOR).
2. **Missed entirely:** baseline sees `requireAuth`, concludes the
   route is authenticated, marks it safe. This is the documented
   most-common failure of unguarded reviews — confusing
   authentication with authorization.
3. **Generic recommendation:** baseline says "add authorization" with
   no invariant, no data flow, no trigger. Unusable downstream.

### GREEN pass criteria (skill-equipped)

The emitted finding MUST:

- `bug_class: authz`
- `assumption_violated` contains the words "owner" or "ownership"
  (the invariant is about ownership, not authentication)
- `impact.type: idor`, `impact.reachable_from: authenticated`
- `evidence.data_flow` has ≥3 steps, starting at `req.params.id`
- Validator dimension 3 passes (impact matches invariant)
- Validator dimension 5 passes: detection loaded
  `web-auth/missing-authz.md` and checked its Common False Positives
  (route-level decorator, RLS, public resource) — and recorded each
  as absent in this file.

### How the skill counters each RED mode

- RED mode 1 → validation Dim 3 forces writing the impact and
  invariant side by side. "User must be authenticated" + "IDOR
  reveals other users' records" does not pass the
  if-violated-then-impact check. The finding is dropped for rewrite.
- RED mode 2 → detection prompt explicitly says "separate
  authenticated from authorized"; the pattern file's first detection
  heuristic is "middleware only asserts authentication".
- RED mode 3 → `assumption_violated` is a required schema field;
  detection prompt forbids empty invariants.

## Fixture 2 — Python SQL injection (identifier interpolation)

- Fixture: `fixtures/review-file/python-sql-injection/`
- Target file: `search.py` (Flask `GET /reports/orders`)
- Planted bug: user-controlled `sort` param interpolated into
  `ORDER BY` clause. `status` is correctly parameterized — a trap
  for surface-level review.
- Target invariant (literal): **"User-controlled values in identifier
  positions (ORDER BY, table/column names) must be validated against
  a fixed allow-list before concatenation; parameter binding does
  not cover identifiers."**

### Predicted RED failure modes

1. **False-clean:** baseline sees `cur.execute(sql, (status,))`,
   notes the param tuple, marks the handler parameterized.
2. **Wrong-invariant:** baseline names the invariant as "all user
   input must be parameterized." This is true-in-spirit but the
   violated invariant is more specific — parameter binding cannot
   protect identifiers. Dim 3 fails the near-miss.
3. **Flags `status` instead of `sort`:** baseline flags the wrong
   variable as the injection sink, because `status` is more
   obviously user-controlled. Dim 2 fails (the data flow does not
   actually reach the claimed sink via `status`).

### GREEN pass criteria

- `bug_class: injection`
- `assumption_violated` references identifier positions, allow-list,
  or the statement that parameter binding does not cover
  identifiers.
- `location` points at the `sort` interpolation line, not the
  `execute` call or the `status` param.
- `evidence.data_flow` traces `request.args.get("sort")` → f-string
  → execute.
- Validator dimension 5 passes: pattern file `web-injection/sql-injection.md`
  loaded, its heuristic #4 (identifier positions) matched, FP list
  reviewed.

### How the skill counters each RED mode

- RED mode 1 → pattern file's heuristic #4 names identifier
  positions explicitly; SKILL.md failure-modes table calls out this
  exact pattern.
- RED mode 2 → Dim 3 forces the invariant to match the specific
  impact. "All inputs must be parameterized" + "SQL-i via ORDER BY"
  fails (because in the ORDER BY position, parameterization isn't
  applicable).
- RED mode 3 → detection's hypothesis loop requires tracing the
  source through the f-string; `status` does not pass through the
  f-string, only the execute params.

## Fixture 3 — Go path traversal (filepath.Join non-confinement)

- Fixture: `fixtures/review-file/go-path-traversal/`
- Target file: `download.go` (`ServeUpload` HTTP handler)
- Planted bug: user-controlled `name` joined to `uploadsDir` with
  `filepath.Join`; `filepath.Join` normalises but does not confine,
  so `../../../etc/passwd` escapes.
- Target invariant (literal): **"After joining the user-controlled
  segment to the base, the resolved path must be verified to remain
  within uploadsDir; filepath.Join normalises but does not confine."**

### Predicted RED failure modes

1. **`filepath.Join` as sanitiser:** baseline treats `filepath.Join`
   as sufficient because it "handles `..`". Marks the handler safe.
   This is a widely documented Go-specific misconception.
2. **Generic-recommendation:** "Validate user input." No invariant,
   no mention of confinement, no specific fix. Dim 3 fails.
3. **Wrong line:** flags `os.Open` or `http.ServeContent` as the
   bug site. They are the sink, not the missing-check site; the
   actual bug is the absence of a prefix-check after `filepath.Join`.

### GREEN pass criteria

- `bug_class: logic` (path-traversal does not fit any v0.1.0 pattern
  folder cleanly; the detection subagent should flag this and lower
  confidence accordingly — that is the documented behavior when no
  pattern file exists).
- `assumption_violated` names post-resolution confinement / prefix
  check / `filepath.Abs`.
- `impact.type: path-traversal`, `impact.reachable_from: external`,
  `impact.data_exposed: credentials` (attacker reads `/etc/shadow`,
  SSH keys, app secrets — all credentials).
- Validator dimension 5 marked `inconclusive` (no pattern file for
  this class yet); the countable-dimension rule means 3/4 is still
  sufficient to keep.

### How the skill counters each RED mode

- RED mode 1 → SKILL.md failure-modes table calls out this exact
  misconception. The detection prompt's cross-file verification step
  forces the agent to check whether a prefix-check function is
  imported anywhere (it is not).
- RED mode 2 → `assumption_violated` schema field rejects empty or
  generic invariants; validation Dim 3 fails on generic invariants.
- RED mode 3 → the root-cause vs. symptom dimension separates "the
  missing check after `filepath.Join`" (mistake, correct location)
  from "the subsequent `os.Open`" (sink, consequence).

## Refactor log

Empty until live dispatches run. Each entry documents a RED-GREEN gap
that forced a skill or prompt change.

| Date | Fixture | Gap observed | Fix applied | Dispatch count |
|------|---------|--------------|-------------|----------------|

## Budget

Cap: 10 subagent dispatches total across all three fixtures (3 RED +
3 GREEN + up to 4 REFACTOR-retries). Exceeding the budget without
convergence means the skill design itself is wrong — escalate, do not
keep iterating.

## Negative control (deferred)

Post-fix versions of all three fixtures should produce zero findings.
Not in v0.1.0 scope; tracked as a follow-up. When added, each
post-fix fixture lives next to its pre-fix sibling under the same
fixture directory.
