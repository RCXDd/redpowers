# Security Review Patterns

Reference material for detection subagents invoked from `redpowers:security-review-file`. This directory is **not a skill** — it is a browsable collection of vulnerability pattern descriptions loaded on demand.

## How patterns are discovered

Detection subagents emit findings with a `bug_class` field (`authz`, `injection`, `crypto`, `logic`, `ssrf`, `xss`, `deserialization`, `supply-chain`). When a subagent suspects a class of bug, it reads the matching folder by prefix:

- `bug_class: authz` → `web-auth/`
- `bug_class: injection` → `web-injection/`

Each file is self-contained; the subagent reads only the one or two it needs.

## Per-pattern file shape

Every pattern file contains, in order: bug class and typical impact header, Anti-Pattern paragraph, Detection Heuristic bullets, one Vulnerable Example, one Fixed Example, Common False Positives, and an expected detection output block. No YAML frontmatter.

## Shipped in v0.1.0

- `web-auth/missing-authz.md`
- `web-injection/sql-injection.md`

## Deferred

Added when false positives or misses justify them: jwt-misuse, idor-and-bola, session-fixation, nosql-injection, command-injection, ssti, race-conditions, integer-overflow, toctou, mass-assignment, weak-hash, hardcoded-secrets, cert-validation, algorithm-binding, ssrf-variants, open-redirect.
