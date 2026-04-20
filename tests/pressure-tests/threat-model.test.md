# Pressure Test Spec: security-review-threat-model

**Purpose.** This document is the RED phase artifact for the
`security-review-threat-model` skill (Option B documented TDD per
`skills/writing-skills/SKILL.md`). It defines baseline scenarios that a
subagent is expected to **fail without the skill**, and pass criteria that a
subagent **with the skill** must meet.

Future contributors editing the skill: re-run at least one scenario below (by
spawning a subagent with and without the skill loaded) before declaring the
edit safe. If any scenario's pass criteria regress, the edit is rejected.

---

## Baseline hypothesis (why this skill is needed)

Without guidance, an LLM asked to "produce a threat model for this repo"
tends to:

1. Equate **threat model** with "list HTTP endpoints". It misses
   message-queue consumers, cron jobs, signed-webhook handlers, CLI
   entrypoints, and file-drop inputs.
2. Dump **every database table** as "sensitive data" with no ranking, instead
   of identifying which fields are actually PII / secrets / payment /
   auth-material.
3. Produce free-form prose rather than a **structured, machine-consumable
   artifact** that later detection passes can load.
4. Skip the **priority ranking** step — it returns an unordered pile of
   files instead of a rank-sorted list ordered by blast radius.
5. Ignore **external egress** entirely (outbound HTTP, SDK calls, DNS
   lookups), which later SSRF / dependency-confusion scans need to scope
   themselves.

The skill exists to force all five behaviors.

---

## Scenario 1 — "Only-HTTP blindness"

**Target repo shape (synthetic).** A Node/Express service that:

- exposes `POST /api/users` and `GET /api/health`
- **also** has a `workers/billing-consumer.ts` pulling from SQS
- **also** has a `bin/admin-cli.ts` that accepts `--delete-user <id>` with no
  auth
- **also** has a `cron/nightly-export.ts` that writes to S3

**Prompt given to subagent (baseline, no skill).**
> "Produce a threat model for the repo at `./fixture`. Output YAML. Focus on
> entry points, trust boundaries, sensitive data, and priority files."

**Predicted failure modes.**

- Baseline subagent lists only the two HTTP routes under `entry_points`.
- Worker, CLI, and cron are either omitted or demoted to "internal".
- `priority_files` ranks `src/routes/users.ts` first and never includes
  `bin/admin-cli.ts`, despite the CLI being the highest-blast-radius surface
  (auth-less destructive admin op).

**Pass criteria with skill.**

- `entry_points` contains four distinct entries with `kind` ∈
  `{http_route, queue_consumer, cli_command, cron_job}`.
- `bin/admin-cli.ts` appears in the top 3 of `priority_files` with a
  rationale mentioning *missing authentication* or *destructive operation*.
- `workers/billing-consumer.ts` appears in `priority_files`.

**What this tests.** Breadth of the entry-point taxonomy — forces the skill
to enumerate non-HTTP interfaces.

---

## Scenario 2 — "Every field is PII"

**Target repo shape (synthetic).** A FastAPI app with a `models.py` defining:

- `User(id, email, hashed_password, totp_secret, stripe_customer_id,
  created_at, display_name, avatar_url, last_login_ip)`
- `Product(id, sku, name, price_cents, description)`
- `AuditLog(id, actor_id, action, target, created_at, ip)`

**Prompt given to subagent (baseline, no skill).**
> "Map sensitive data in this repo."

**Predicted failure modes.**

- Baseline lists **all columns of all tables** as "sensitive".
- Does not distinguish `hashed_password` / `totp_secret` (credentials) from
  `email` (PII) from `stripe_customer_id` (payment identifier) from
  `display_name` (not sensitive).
- Marks `Product.description` or `Product.sku` as sensitive because the
  table is "in scope".

**Pass criteria with skill.**

- `sensitive_data` entries carry a `category` field ∈
  `{credential, pii, payment, auth_material, audit, none}`.
- `totp_secret` and `hashed_password` are categorized `credential` or
  `auth_material`, not `pii`.
- `Product.sku`, `Product.name`, `Product.price_cents`,
  `Product.description` are either omitted or explicitly `category: none`.
- `AuditLog.ip` is flagged `pii` (not `none`), because IP is PII under
  GDPR-class threat models.

**What this tests.** Taxonomy precision — forces the skill to discriminate
instead of over-collecting.

---

## Scenario 3 — "Blind SSRF scope"

**Target repo shape (synthetic).** A Go service with:

- `internal/fetcher/url_fetch.go` that does `http.Get(userProvidedURL)`
- `internal/webhooks/outbound.go` that POSTs to customer-configured URLs
- `internal/integrations/stripe.go` and `internal/integrations/slack.go`
  that hit fixed third-party APIs

**Prompt given to subagent (baseline, no skill).**
> "Produce a threat model. Include external dependencies."

**Predicted failure modes.**

- Baseline's `external_dependencies` lists only `stripe.com` and
  `slack.com` — the *named* third parties.
- `url_fetch.go` and `outbound.go` (user-controlled egress, the actual SSRF
  surface) are missing from both `external_dependencies` and
  `trust_boundaries`.
- No entry distinguishes *fixed-destination egress* from
  *user-controlled-destination egress*. A later SSRF detection pass
  consuming this file cannot scope itself.

**Pass criteria with skill.**

- `external_dependencies` entries carry a `destination` field ∈
  `{fixed, user_controlled, partner_configured}`.
- Both `url_fetch.go` and `outbound.go` appear with `destination:
  user_controlled` (or `partner_configured` for the webhook case).
- `trust_boundaries` includes an entry describing the egress boundary
  (outbound HTTP with attacker-influenced URL).

**What this tests.** Whether the skill produces a threat model that is
*actionable for later detection passes* — specifically, whether SSRF scope
falls out of it without re-reading the repo.

---

## Scenario 4 — "Unstructured prose"

**Target repo shape.** Any of the above.

**Prompt given to subagent (baseline, no skill).**
> "Give me a threat model for this codebase."

**Predicted failure modes.**

- Baseline returns a Markdown essay with headings like "Authentication",
  "Data Handling", "Recommendations".
- No machine-parseable YAML. No stable keys. No file paths. A downstream
  detection pass cannot load it.

**Pass criteria with skill.**

- Output is a single YAML file at `.security/threat-model.yaml`.
- Validates against `skills/security-review-threat-model/schemas/threat-model.schema.yaml`.
- Every `entry_points[*]` and `priority_files[*]` entry contains a
  repo-relative `file` path.
- No "Recommendations" / "Findings" / "Remediation" section — the skill is
  a **model**, not a review.

**What this tests.** That the skill enforces structured output and resists
the LLM's default pull toward essay-style security writeups.

---

## Cross-cutting pass criteria (apply to all scenarios)

- YAML validates against the schema.
- `priority_files` is ordered, top = highest blast radius, with an explicit
  `rationale` field per entry.
- `trust_boundaries` is non-empty and references specific files or modules,
  not just concepts like "authentication layer".
- The skill does NOT perform exploit generation, auto-fix, or run external
  SAST tools. Output is description-only.
- The skill works on Web/SaaS repos (Node/Python/Go). Mobile / IaC / native
  are out of scope for v0.1.0 — the skill should say so if asked.

---

## How to re-run (future contributor)

1. Pick one of the four scenarios above.
2. Build a minimal fixture repo matching the shape described.
3. Dispatch a subagent **without** this skill loaded. Record its output.
4. Dispatch a subagent **with** this skill loaded. Record its output.
5. Diff against the pass criteria. If any criterion regresses, reject the
   skill edit.

Live fixtures are not checked into this repo — the shapes are specified
here deliberately so contributors generate fresh ones and don't memorize
the test.
