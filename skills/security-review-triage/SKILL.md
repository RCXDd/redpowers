---
name: security-review-triage
description: Use when a security scan has produced a raw findings YAML (from redpowers:security-review-file or redpowers:security-review-repo) and the user says "triage findings", "prioritize vulnerabilities", "what should I fix first", "order these by severity", "/impact", or "now what" after a scan completes, or signals "I have a pile of findings and no idea which ones are actually urgent", or has duplicate findings across files, or suspects some findings chain into higher impact. NOT for running scans, generating exploits, writing patches, or CVSS scoring.
---

# security-review-triage

## Overview

Turn raw findings into a **P0–P3** action plan by reachability, with
duplicates collapsed and exploit chains surfaced.

**Core principle.** Raw findings over-count and under-rank. Four SQL
injections with one root cause are one issue. Two mediums that compose
to a critical are critical. CVSS lies about reachability; ranking
lives on the reachability quadrant.

## When NOT to use

- Running a scan → `redpowers:security-review-file` or `redpowers:security-review-repo`.
- Building a threat model → `redpowers:security-review-threat-model`.
- Exploit code, patches, SARIF, CVSS, or GitHub Issues — out of scope.

## Input / Output

**In:** YAML list of findings conforming to
`../security-review-file/schemas/finding.schema.yaml` (the canonical
finding shape — produced by `redpowers:security-review-file`,
consumed here). Optionally `.security/threat-model.yaml` for
disambiguating reach.

**Out:** Markdown report per `templates/report.template.md`. Mandatory
sections: Executive Summary (5 bullets), P0, P1, P2, P3, Recommended
Fixes, Open Questions. Empty sections render `_None._`.

## Process

Three subagents, strictly sequential. Each pass consumes a named
artifact and produces the next:

1. **Dedup pass** — `prompts/dedup.md`. Input: raw findings list
   (per `../security-review-file/schemas/finding.schema.yaml`). Output:
   `deduped_findings.yaml` — same shape as input, with optional
   `locations:` list and `merged_from:` for grouped entries.
2. **Chaining pass** — `prompts/chaining.md`. Input:
   `deduped_findings.yaml`. Output: `chains.yaml` with chain entries
   referencing member ids (authz+SSRF, race+IDOR, debug-leak+weak-JWT,
   open-redirect+OAuth).
3. **Ranking pass** — `prompts/ranking.md`. Input: BOTH
   `deduped_findings.yaml` AND `chains.yaml`. Output: `ranked.yaml`
   with four buckets P0–P3 containing findings and chain entries.
   Chains rank on combined impact; members keep their individual rank
   annotated with `chain_member_of`.
4. **Render pass** — Input: `ranked.yaml`. Output: the Markdown triage
   report using `templates/report.template.md`. Placeholders use
   `<ANGLE_BRACKETS>`.

## Failure modes this skill exists to prevent

If your output has any of these, you have failed the skill.

| Failure                                             | Counter                                                    |
|-----------------------------------------------------|------------------------------------------------------------|
| Four dupes of one bug appear as four entries.       | Dedup pass.                                                |
| Two P2s that chain to P0 stay P2.                   | Chain entry ranks on combined impact.                      |
| Missing-CSP ranked alongside a real IDOR.           | Reachability rubric, not CVSS (`prompts/ranking.md`).      |
| CVSS / "Critical/High/Medium/Low" in output.        | Ranking prompt forbids those terms.                        |
| Prose essay instead of structured report.           | Template enforces P0–P3 + Executive Summary shape.         |
| Same fix listed four times under Recommended Fixes. | Group fixes by shared root cause.                          |

## Validation before returning

- Executive Summary is exactly 5 bullets.
- `Open Questions` heading is present (body may be `_None._`).
- Rendering follows `templates/report.template.md` verbatim — no
  freelancing on priority labels or added sections.

Print the report + summary `P0: A | P1: B | P2: C | P3: D`.

## Testing

Pressure-test spec: `tests/pressure-tests/triage.test.md`. Three
scenarios — dedup, chain-elevation, defense-in-depth vs real hole.
Re-run at least one before shipping edits.
