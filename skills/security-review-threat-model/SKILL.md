---
name: security-review-threat-model
description: Use when performing a first-time security pass on a Web/SaaS repo (Node, Python, Go) and no shared threat model exists yet, when the user says "build threat model", "security audit this repo first time", "map attack surface", or signals "don't know what matters in this repo" / "need to know what's sensitive before reviewing code". Precondition for security-review-file and security-review-repo.
---

# security-review-threat-model

## Overview

Produce an editable threat model at `.security/threat-model.yaml` that
serves as shared context for every subsequent security scan in this repo.

**Core principle.** Detection passes without a threat model do blind
pattern-matching. The threat model is the context in which "critical" is
even defined.

This skill does NOT perform a security review. It produces the map the
review will run against.

## When NOT to use

- `.security/threat-model.yaml` already exists and is fresh → skip, let the
  user edit it manually instead.
- Repo is Mobile / Infrastructure-as-Code / native binary → out of scope
  for v0.1.0.
- User wants a finding, not a model → route to `security-review-file` or
  `security-review-triage` instead.

## Output

A single file at `.security/threat-model.yaml`, conforming to
`skills/security-review-threat-model/schemas/threat-model.schema.yaml`.

Required top-level keys: `version`, `repo`, `generated_at`, `framework`,
`entry_points`, `trust_boundaries`, `sensitive_data`,
`external_dependencies`, `priority_files`.

The file is meant to be edited by hand afterwards. Treat it as a starting
point, not a verdict.

## Process

Dispatch four subagents in this order. The first three can run in parallel
after (1) completes. The fourth depends on all three.

1. **Planning** — infer framework and architectural shape.
   Prompt: `prompts/planning.md`.
2. **Entry-points** — enumerate every external or scheduled interface.
   Prompt: `prompts/entry-points.md`.
3. **Data-flow** — map sensitive data + external egress.
   Prompt: `prompts/data-flow.md`.
4. **Synthesis** — merge, derive trust boundaries, rank priority files,
   write `.security/threat-model.yaml`. Prompt: `prompts/synthesis.md`.

Pass each subagent the corresponding prompt file verbatim plus the repo
root path. Collect their YAML outputs and hand them to the synthesis
subagent as literal inputs.

## Failure modes this skill exists to prevent

These are the patterns an unguided LLM exhibits on this task. If your
output has any of them, you have failed the skill.

| Failure                                                        | Counter                                                                     |
|----------------------------------------------------------------|-----------------------------------------------------------------------------|
| "Entry points = HTTP routes." Workers, CLIs, crons dropped.    | Entry-points subagent MUST search per-kind; see taxonomy table in its prompt. |
| Every DB column marked "sensitive".                            | Data-flow subagent uses a closed `category` enum including `none`.          |
| Only named third parties in `external_dependencies`.           | `destination` field distinguishes `fixed` / `partner_configured` / `user_controlled`. |
| Prose essay instead of YAML.                                   | Synthesis writes YAML conforming to the schema. No Recommendations section. |
| Unranked `priority_files`.                                     | Synthesis ranks by blast-radius heuristics in `prompts/synthesis.md`.       |
| Hashed passwords filed under `pii`.                            | Hashed passwords = `credential`. IP addresses = `pii`. Enforced in data-flow prompt. |

## Red Flags — STOP and re-dispatch

- Output is Markdown. → Re-run synthesis with explicit YAML instruction.
- `entry_points` contains only `kind: http_route`. → Re-run entry-points
  subagent; it skipped the non-HTTP taxonomy.
- `priority_files` is present but unordered, or lacks `rationale`. → Re-run
  synthesis.
- Any `file:` value does not exist in the repo. → Reject; the subagent
  hallucinated a path.

## Scope

In scope: Web/SaaS source (Node, Python, Go). Out of scope: exploit
generation, auto-fix, external SAST tools (Semgrep, CodeQL), IaC, mobile,
native. These are deliberate v0.1.0 constraints — do not expand.

## Validation before returning

- `.security/threat-model.yaml` exists and parses as YAML.
- Every required key from the schema is present.
- `entry_points` length ≥ 1.
- `priority_files` is ordered and each entry has `rationale`.
- No section named "Recommendations", "Findings", or "Remediation".

Report to the user: path to the file, and counts (entry points, sensitive
fields, priority files). Tell them to edit the file before running
`security-review-file`.

## Testing

Pressure-test specification: `tests/pressure-tests/threat-model.test.md`.
Four scenarios, each targeting one documented failure mode. Re-run at
least one before shipping edits to this skill.
