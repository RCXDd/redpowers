---
name: security-review-threat-model
description: Use when performing a first-time security pass on a Web/SaaS repo (Node, Python, Go) and no shared threat model exists yet, when the user says "build threat model", "security audit this repo first time", "map attack surface", or signals "don't know what matters in this repo" / "need to know what's sensitive before reviewing code". Precondition for redpowers:security-review-file and redpowers:security-review-repo.
---

# security-review-threat-model

## Overview

Produce an editable threat model at `.security/threat-model.yaml` — the
shared context every subsequent security scan reads.

**Core principle.** Detection without a threat model is blind
pattern-matching. The threat model defines what "critical" means here.
This skill does NOT perform a review; it produces the map the review
runs against.

## When NOT to use

- `.security/threat-model.yaml` exists and is fresh → let the user edit
  manually.
- Repo is out of scope (see Scope).
- User wants a finding, not a model → route to `redpowers:security-review-file`
  or `redpowers:security-review-triage`.

## Scope

In scope: Web/SaaS (Node, Python, Go). Out of scope: mobile, IaC, native
binaries, exploit generation, auto-fix, external SAST. Deliberate v0.1.0
constraints — do not expand.

## Output

`.security/threat-model.yaml`, conforming to
`skills/security-review-threat-model/schemas/threat-model.schema.yaml`.

Required keys: `version`, `repo`, `generated_at`, `framework`,
`entry_points`, `trust_boundaries`, `sensitive_data`,
`external_dependencies`, `priority_files`. Edit by hand afterwards.

## Process

Four subagents. (2) and (3) run in parallel after (1); (4) depends on all.

1. **Planning** — framework + architectural shape. `prompts/planning.md`.
2. **Entry-points** — every external/scheduled interface. `prompts/entry-points.md`.
3. **Data-flow** — sensitive data + external egress. `prompts/data-flow.md`.
4. **Synthesis** — merge, derive trust boundaries, rank priority files,
   write the YAML. `prompts/synthesis.md`.

Pass each subagent its prompt verbatim plus the repo root. Entry-points
and data-flow receive `planning.yaml` as context so they know which
non-HTTP surfaces exist. Hand all three outputs to synthesis as literal
inputs.

All enums (kinds, auth, categories, destinations) live in
`prompts/taxonomy.md`. Dispatch prompts reference it rather than
redefining.

## Failure modes this skill exists to prevent

If your output has any of these, you have failed the skill.

| Failure                                                    | Counter                                                              |
|------------------------------------------------------------|----------------------------------------------------------------------|
| "Entry points = HTTP routes." Workers, CLIs, crons dropped.| Search every `kind` in `prompts/taxonomy.md`.                        |
| Every DB column marked "sensitive".                        | Closed `category` enum, includes `none`.                             |
| Only named third parties in `external_dependencies`.       | `destination` is `fixed` / `partner_configured` / `user_controlled`. |
| Prose essay instead of YAML.                               | Synthesis emits schema-conformant YAML. No Recommendations section.  |
| Unranked `priority_files`.                                 | Rank by blast-radius heuristics in `prompts/synthesis.md`.           |
| Hashed passwords filed under `pii`.                        | Hashed passwords = `credential`. IPs = `pii`.                        |

## Validation before returning

- File parses as YAML and contains every required schema key.
- `entry_points` length ≥ 1.
- `priority_files` ordered; each has `rationale`.
- No "Recommendations", "Findings", or "Remediation" section.
- Every `file:` value exists in the repo.

Report path + counts (entry points, sensitive fields, priority files).
Tell the user to edit before running `redpowers:security-review-file`.

## Testing

Pressure-test spec: `tests/pressure-tests/threat-model.test.md`. Four
scenarios, one per failure mode. Re-run at least one before shipping edits.
