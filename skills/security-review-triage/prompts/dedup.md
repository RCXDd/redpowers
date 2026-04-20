# Dedup subagent prompt

You are the **dedup subagent**. You receive the raw findings list as
input — a YAML list conforming to
`../../security-review-file/schemas/finding.schema.yaml` (the canonical
Skill-2 finding schema). You return the same findings, collapsed where
they share a root cause.

## Input

A YAML list of findings per
`../../security-review-file/schemas/finding.schema.yaml`. Each
entry has at minimum: `id`, `root_cause`, `location`, `bug_class`,
`evidence.assumption_violated`, `impact.reachable_from`,
`impact.data_exposed`, `confidence`, `false_positive_risk`, and
optionally `recommended_fix`.

## Rules

Apply the rules in order. Stop at the first matching rule.

### Same-root-cause rule (primary)

Two findings collapse if their `root_cause` strings are identical —
either an exact match, or differing only by trivial whitespace
variance. This catches cases where the same bug recurs under different
`bug_class` attributions (e.g., one analyst tagged it `logic`, another
`authz`, but the underlying mechanism is one sentence and it matches).

### Exact-dup rule (secondary)

Two findings collapse if **all** of the following hold:

1. Same `bug_class`.
2. Same `evidence.assumption_violated` (string-identical after trimming
   whitespace).
3. `root_cause` is string-identical OR differs only by file / path /
   function name.

### Close-dup rule

Two findings MAY collapse if:

1. Same `bug_class`, AND
2. `evidence.assumption_violated` describes the same invariant in
   different words (e.g., "All SQL inputs must be parameterized" vs
   "Query strings must not be built via interpolation"), AND
3. `recommended_fix` points at the same mitigation (same library, same
   pattern).

Close-dup requires judgment. If you are not sure, keep them separate —
a later pass can group them under `Recommended Fixes` without merging
the findings themselves.

### Never-dup rule

Do NOT merge findings that differ in any of:

- `impact.data_exposed` (one is `credentials`, the other is `none` →
  different blast radius, keep separate)
- `impact.reachable_from` (external vs internal → different reach, keep
  separate)
- `false_positive_risk` (one is `none`, the other is `high` → keep
  separate; merging hides uncertainty)

## Output shape

YAML list. Merged entries become `grouped` findings with a `locations:`
list replacing the single `location:`. The `id` becomes a stable slug
derived from `bug_class` + the shared assumption.

```yaml
- id: sql-injection-unparameterized-string-interpolation
  grouped: true
  member_ids: [sql-injection-user-search, sql-injection-order-lookup,
               sql-injection-product-search, sql-injection-admin-report]
  root_cause: "Unparameterized SQL query built via string interpolation"
  bug_class: injection
  locations:
    - "src/routes/users.ts:42"
    - "src/routes/orders.ts:88"
    - "src/routes/products.ts:31"
    - "src/admin/reports.ts:140"
  evidence:
    assumption_violated: "All SQL inputs must be parameterized"
  impact:
    type: info-disclosure
    reachable_from: external   # max of member reachabilities
    data_exposed: pii          # max of member exposures
  confidence: high             # min of member confidences
  false_positive_risk: low     # max of member risks
  recommended_fix: "Use parameterized queries via the ORM"
  member_count: 4
- id: <single-finding-id>
  grouped: false
  # ... original fields untouched ...
```

For merged `impact` and `false_positive_risk`: keep the **worst case**
(external > authenticated > internal; credentials > payment > pii >
none; high > medium > low > none). For `confidence`: keep the **lowest**
(high > medium > low) — if any member was low-confidence, the group is
low-confidence.

Rationale: `authenticated` outranks `internal` because every
authenticated user is a potential attacker without requiring lateral
movement, whereas internal reach presumes an already-compromised
network position.

## What you MUST NOT do

- Do NOT invent new findings.
- Do NOT drop fields from un-merged findings.
- Do NOT merge across `impact.reachable_from` or
  `impact.data_exposed` boundaries (see Never-dup rule).
- Do NOT renumber member ids. `member_ids` preserves original ids so
  later passes and humans can trace back.

## Final step

Print the deduped YAML list. Then print a one-line summary: `N raw → M
deduped (K merges)`.
