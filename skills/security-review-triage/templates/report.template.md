# Security Triage Report

Generated: <DATE>
Findings analyzed: <N_RAW> raw -> <N_DEDUPED> deduped -> <N_CHAINS> chains

## Executive Summary

Exactly five bullets. First bullet names the highest-ranked item.

- <HEADLINE - e.g., "1 P0 externally exploitable IDOR in billing; payment data exposed">
- <SECOND_LINE - e.g., "1 P0 chain: auth-bypass + SSRF exposes cloud metadata">
- <THIRD_LINE - e.g., "3 P1 auth gaps across admin routes">
- <FOURTH_LINE - e.g., "4 SQL-injection findings collapsed to one group (parameterization fix)">
- <FIFTH_LINE - e.g., "5 P3 hardening gaps; none chain to higher-rank issues">

## P0 - Exploitable externally, sensitive data

For each P0 entry, render the block below. If the list is empty, write
"_None._" under this heading.

### <id> [chain if applicable]

- **Location(s):** <file:line, file:line, ...>
- **Root cause:** <one-sentence root_cause>
- **Reproduction:** <reproduction_hint>
- **Rank rationale:** <which quadrant and why - name reachability, auth-crossing, data_exposed>
- **False-positive risk:** <none|low|medium|high>
- **Chain members:** <list member ids - only if this entry is a chain>

## P1 - High impact, harder to reach

For each P1 entry:

### <id> [- part of chain `<chain-id>` if applicable]

- **Location(s):** <file:line, ...>
- **Root cause:** <one-sentence root_cause>
- **Reproduction:** <reproduction_hint>
- **Rank rationale:** <which quadrant and why>
- **False-positive risk:** <none|low|medium|high>

## P2 - Requires chain or internal access

For each P2 entry, same block shape as P1.

## P3 - Defense-in-depth

For each P3 entry, render a shorter block (no reproduction, since these
are not standalone exploitable):

### <id>

- **Location(s):** <file:line, ...>
- **Root cause:** <one-sentence root_cause>
- **Rank rationale:** <why this is defense-in-depth and not higher>
- **False-positive risk:** <none|low|medium|high>

## Recommended Fixes

Group by shared root cause, not one entry per finding. One bullet per
shared mitigation.

Sort fixes by count of findings addressed, descending. Ties broken by
highest-rank (lowest P-number) affected finding.

- **<short fix title>** - applies to: <list of finding or group ids>
  - Fix: <recommended_fix copied from the group or synthesized if grouped>

## Open Questions

Things the triage could not resolve automatically. A human reviewer
must address each before shipping fixes. If empty, write "_None._"
under this heading - the heading itself is always present.

- <question - e.g., "Does `lib/fetcher/fetch.ts` have any caller outside `/api/admin/*`? If yes, the chain rank changes.">
- <question>

---

## Rendering notes (for the orchestrator, not the reader)

- Placeholders in angle brackets are substitution points.
- Every heading above is mandatory, even when the section is empty.
  Write "_None._" as the body.
- The Executive Summary is exactly five bullets - no more, no less.
- Do not add a "Remediation Plan", "Risk Score", "CVSS", or "Severity"
  section. This skill explicitly rejects CVSS.
- Do not add exploit code. Reproduction hints are one-or-two-line
  capability descriptions.
