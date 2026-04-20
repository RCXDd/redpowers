---
name: security-review-file
description: Use when the user wants a security review, audit, or vulnerability scan of ONE specific source file — "security review this file", "audit this file", "check for vulnerabilities in X.ts", "scan this module", "find bugs in auth.py", "look for security issues in <file>" — or suspects a specific handler or module is risky and wants a deep per-file audit. Does NOT trigger on generic "review this code" without security signalling. Optional precondition is a `.security/threat-model.yaml` from redpowers:security-review-threat-model. Output feeds redpowers:security-review-triage.
---

# security-review-file

## Overview

Produce a YAML list of validated security findings for ONE file via
three subagent passes: **Planning → Detection (parallel) →
Validation**. Every emitted finding survives a five-dimension
validator and names the broken invariant as a literal sentence.

**Core principle.** Finding the right code location is not finding
the bug. The Vidoc reproduction of Mythos showed that models
regularly mis-name the violated invariant even when pointing at the
correct line — the impact claim then fails to match reality. This
skill makes the invariant a first-class output and separately checks
that violating THAT invariant produces the claimed impact.

## When NOT to use

- Whole-repo scan → `redpowers:security-review-repo`.
- Rank raw findings → `redpowers:security-review-triage`.
- No threat model yet → `redpowers:security-review-threat-model` first.
- "Review this code" without security language — general code review.
- Out of scope: mobile, IaC, native, vendored deps.

## Scope

Single-file review for Web/SaaS in Node, Python, Go. No SAST, no
exploit code, no patches, no CVSS. Deliberate v0.1.0 constraints.

## Output

A YAML list where every entry conforms to
`schemas/finding.schema.yaml`. No prose around the YAML. Findings
passing <3 validator dimensions MUST be dropped, not emitted.

## Process

Pass 2 runs one subagent per high-priority chunk, in parallel. Pass 3
runs one subagent per candidate finding.

1. **Planning** — `prompts/planning.md`. One subagent partitions the
   target file into **semantic chunks** (functions, classes, handlers,
   middleware groups — NOT line ranges) and ranks them
   `input-processing > auth > crypto > DB-access > rest`.

2. **Detection (parallel)** — `prompts/detection.md`. One fresh
   subagent per `high`-priority chunk, with repo-read permission for
   cross-file invariant checks. Works **hypothesis-driven**: "I
   suspect X when Y. To verify, I will read Z." Loads pattern files
   from `skills/security-review-patterns/<class>/<name>.md` on demand
   per suspected bug class — never preloaded.

3. **Validation** — `prompts/validation.md`. One validator per
   candidate. Five dimensions (root-cause-vs-symptom, reachability,
   impact–invariant match, realistic trigger, FP-check); ≥3 must
   pass. Dim 3 is the wolfSSL check: the claimed impact must follow
   from violating the *named* invariant, not a near-miss one. <3 →
   drop. 3–4 → `false_positive_risk: medium`. 5 → `none|low`.

Pass each subagent its prompt verbatim plus the target file path;
detection subagents also receive the chunk slice they own.

## Failure modes this skill exists to prevent

If your output has any of these, you have failed the skill.

| Failure                                                   | Counter                                                      |
|-----------------------------------------------------------|--------------------------------------------------------------|
| Right location, wrong invariant (wolfSSL).                | Dim 3 names the invariant as a literal sentence.             |
| "Authenticated, therefore safe."                          | Detection separates authenticated from authorized.           |
| `execute(sql, params)` declared safe despite `ORDER BY` interpolation. | Heuristics cover identifier positions.                       |
| `filepath.Join` treated as confinement.                   | Heuristic names post-resolution prefix check.                |
| Generic "validate input" without an invariant.            | `assumption_violated` is schema-required.                    |
| Prose essay instead of schema-conformant YAML.            | Validator rejects unparseable output.                        |
| Single-dimension findings shipped.                        | Emit only if ≥3 pass.                                        |

## Validation before returning

- YAML parses; every entry validates against the schema.
- Every `location:` resolves in the target file.
- `validated_dimensions` has ≥3 entries per finding.
- `assumption_violated` is a complete sentence, not a fragment.
- No exploit payloads in `reproduction_hint`.

Print the YAML. Then: `N candidates → M validated (K dropped)`.

## Testing

Pressure-test spec: `tests/pressure-tests/review-file.test.md`. Three
RED-GREEN scenarios (Node IDOR, Python SQL-i, Go path-traversal). Re-run
at least one before shipping edits.
