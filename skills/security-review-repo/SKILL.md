---
name: security-review-repo
description: Use when the user wants a whole-repo security pass — "audit entire repo", "security scan this codebase", "find all vulnerabilities in this repo", "full security pass", "whole-repo security review" — or signals they want every high-risk file checked, not just one named file. NOT for single-file audits (use redpowers:security-review-file) and NOT for threat-model-only requests like "map attack surface" (use redpowers:security-review-threat-model). Orchestrates the other three redpowers:security-review-* skills across a repo with a scope + cost handshake.
---

# security-review-repo

## Overview

Whole-repo orchestrator. Sequences
`redpowers:security-review-threat-model` →
`redpowers:security-review-file` (per file, serial) →
`redpowers:security-review-triage`, with scope + cost handshake.

**Core principle.** Detection is Skill 2's job; ranking is Skill 3's.
This skill **keeps the user in control of scope and cost** and
refuses to invent results when the repo is clean.

## When NOT to use

- Single file → `redpowers:security-review-file`.
- Threat model only → `redpowers:security-review-threat-model`.
- Triaging an existing YAML → `redpowers:security-review-triage`.
- Out of scope (v0.1.0): exploit gen, auto-fix, SAST, SARIF, GitHub
  issues, regression-diffing, CI hooks, parallel per-file scanning,
  incremental mode, monorepo workspaces.

## Orchestration (strict sequence)

### 1. Threat-model check

`.security/threat-model.yaml` missing OR `generated_at` > 14 days old
→ invoke `redpowers:security-review-threat-model`; confirm file on
disk before continuing. Fresh + present → ask ONCE: reuse or refresh?
Never run detection without a persisted threat model.

### 2. Scope + cost handshake (blocking)

Report to the user: total `priority_files` count, chosen top-N
(default **20**, user may override), and a stub estimate — wording
acceptable: `"~$10/file median (Vidoc-scale), top-20 ≈ $200; revise
after first file lands."` **Wait for explicit confirmation.** Do not
proceed on silence.

### 3. Per-file scan loop (serial)

For each file in `priority_files[0:N]`: dispatch
`redpowers:security-review-file` against it, passing the threat model
as context; append returned findings to an accumulator; track
per-file cost + running median.

- **Every 5 files:** one-line checkpoint —
  `[n/N] scanned, running ≈ $X, projected ≈ $Y.`
- **Flag + ask** if one file's cost > 3× running median (likely huge
  / pathological): skip, continue, or abort.
- **Hard pause** if cumulative cost > 120% of initial estimate:
  continue, stop, or re-budget.

### 4. Aggregation

Write accumulator to `.security/findings-raw.yaml` — single YAML
list, each entry conforms to
`skills/security-review-file/schemas/finding.schema.yaml`. No prose,
no wrapper.

### 5. Triage

Invoke `redpowers:security-review-triage` on the aggregated file,
even if empty. Capture its Markdown report verbatim.

### 6. Delivery

Save to `.security/triage-report-<ISO-date>.md` (UTC). Print the
Executive Summary (5 bullets) to chat. Report: scanned N, total
findings, P0–P3 split, total cost.

## Failure modes this skill prevents

| Failure                                       | Counter                                          |
|-----------------------------------------------|--------------------------------------------------|
| Scans before a threat model exists.           | Step 1 gate.                                     |
| No scope/cost disclosure; surprise bill.      | Step 2 handshake is blocking.                    |
| One pathological file silently blows budget.  | 3× median flag + 120% cumulative hard pause.     |
| Parallel per-file dispatch.                   | Loop is explicitly serial.                       |
| Clean repo → invented P0s to "look useful".   | Triage runs unchanged; empty sections stay empty.|
| Raw findings dumped without triage.           | Step 5 mandatory even if list is empty.          |

## Validation before returning

- `.security/findings-raw.yaml` parses as a YAML list.
- `.security/triage-report-<ISO-date>.md` exists with P0–P3 headings.
- Executive Summary printed to chat = exactly 5 bullets.
- Scanned count = confirmed N (or N minus user-approved skips).

## Testing

Pressure-test spec: `tests/pressure-tests/review-repo.test.md`.
Three scenarios — missing threat model, large-repo budget gate,
clean scan with zero P0/P1. Re-run at least one before shipping edits.
