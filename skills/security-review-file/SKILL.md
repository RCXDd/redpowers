---
name: security-review-file
description: Use when the user wants a security review, audit, or vulnerability scan of ONE specific source file — "security review this file", "audit this file", "check for vulnerabilities in X.ts", "find bugs in auth.py" — or suspects a specific handler is risky and wants a deep per-file audit. Does NOT trigger on generic "review this code" without security framing. Optional precondition: `.security/threat-model.yaml` from redpowers:security-review-threat-model. Output feeds redpowers:security-review-triage.
---

# security-review-file

## Overview

Produce a YAML list of validated security findings for ONE file via
three subagent passes: **Planning → Detection (parallel) →
Validation**. Every emitted finding survives a five-dimension
validator and names the broken invariant as a literal sentence.

**Core principle.** The right code location is not the bug. Models
mis-name the violated invariant even when pointing at the correct
line; the impact claim then fails to match reality. This skill makes
the invariant a first-class output and checks that violating THAT
invariant produces the claimed impact.

## When NOT to use

- Whole-repo scan → `redpowers:security-review-repo`.
- Rank raw findings → `redpowers:security-review-triage`.
- No threat model yet → `redpowers:security-review-threat-model`.
- Generic "review this code" without security framing.
- Out of scope: mobile, IaC, native, vendored deps.

## Scope

Single-file review for Web/SaaS in Node, Python, Go. No SAST, no
exploit code, no patches, no CVSS. v0.1.0.

## Output

A YAML list where every entry conforms to
`schemas/finding.schema.yaml`. No prose around the YAML. Findings
with <3 passed dimensions MUST be dropped.

## Process

Detection fans out one subagent per high-priority chunk; validation
runs one per candidate.

1. **Planning** — `prompts/planning.md`. Partition into semantic
   chunks (functions, classes, handlers — NOT line ranges), rank
   `input-processing > auth > crypto > DB-access > rest`.
2. **Detection (parallel)** — `prompts/detection.md`. Fresh subagent
   per `high` chunk, hypothesis-driven, loads pattern files from
   `skills/security-review-patterns/` on demand.
3. **Validation** — `prompts/validation.md`. Five dimensions; <3 →
   drop, 3–4 → `medium`, 5 → `none|low`. Dim 3 (wolfSSL): claimed
   impact must follow from violating the *named* invariant.

Pass each subagent its prompt verbatim plus the target file path;
detection subagents also get their chunk slice.

## Failure modes this skill prevents

Any of these in your output means you failed.

| Failure                                                   | Counter                                                      |
|-----------------------------------------------------------|--------------------------------------------------------------|
| Right location, wrong invariant (wolfSSL).                | Dim 3 names the invariant as a literal sentence.             |
| "Authenticated, therefore safe."                          | Detection separates authenticated from authorized.           |
| `execute(sql, params)` safe despite `ORDER BY` interpolation. | Heuristics cover identifier positions.                   |
| `filepath.Join` treated as confinement.                   | Heuristic names post-resolution prefix check.                |
| Generic "validate input" without an invariant.            | `assumption_violated` is schema-required.                    |
| Prose essay instead of YAML.                              | Validator rejects unparseable output.                        |

Before returning: confirm schema-valid YAML and every row carries a
literal-sentence `assumption_violated` with `validated_dimensions`
length ≥ 3. Then print the YAML and a tally:
`N candidates → M validated (K dropped)`.

## Testing

Pressure spec: `tests/pressure-tests/review-file.test.md`. Three
scenarios (Node IDOR, Python SQL-i, Go path-traversal). Re-run one
before shipping edits.
