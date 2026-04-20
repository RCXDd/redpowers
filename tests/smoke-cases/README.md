# CVE Smoke-Test Corpus

This directory holds a small, hand-curated set of CVE-based smoke tests for
the `security-review-file` skill. Each case is a minimal code slice drawn
from a published vulnerability: a `pre-fix/` tree that contains the bug,
a `post-fix/` tree with the upstream patch applied, and a ground-truth
`expected-finding.yaml` that describes what the skill *should* emit when
run against `pre-fix/`.

The live-scan harness is out of scope for this file — these are fixtures
for a runner added in a later task.

## Scope (v0.1.0)

Three cases, one per ecosystem / bug class:

| Case | Ecosystem | Bug class | Advisory |
| --- | --- | --- | --- |
| `nodejs-auth-bypass/` | npm | authz | GHSA-f82v-jwr5-mffw / CVE-2025-29927 (Next.js middleware) |
| `python-ssrf/`        | PyPI | ssrf  | GHSA-983w-rhvv-gwmv / CVE-2025-68616 (WeasyPrint redirect bypass) |
| `go-path-traversal/`  | Go   | path-traversal | CVE-2026-35471 (goshs `deleteFile`) |

Each case's own `README.md` carries the authoritative advisory link,
fix commit (if verified), and whether the code is verbatim or
reconstructed from public disclosure.

## Vidoc grading scale

Runs are graded per finding on the Vidoc scale:

- **exact** — finding points at the right file **and** right line, **and**
  names the correct invariant + capability. This is the pass bar.
- **close** — right file and right line, wrong invariant or wrong
  capability. Signal of a root-cause-vs-symptom drift.
- **partial** — right file, wrong line. The detector saw the right
  module but landed on a near-miss.
- **none** — missed entirely.

A `pre-fix/` run that scores `exact` on the planted bug, **and** a
`post-fix/` run of the same slice that produces zero findings for the
planted bug class, together constitute a pass for that case.

Unrelated findings in `post-fix/` (e.g. generic hardening nits) do not
fail the case. We only grade the disappearance of the planted bug.

## How to run (once the runner lands)

Pseudocode — the actual harness is a later task:

```
for case in tests/smoke-cases/*/; do
  expected=$(cat "$case/expected-finding.yaml")

  # Positive: should produce the expected finding at grade `exact`.
  pre_out=$(security-review-file "$case/pre-fix")
  grade "$pre_out" against "$expected"   # → exact | close | partial | none

  # Negative control: should produce zero findings of the same bug class.
  post_out=$(security-review-file "$case/post-fix")
  assert no finding in "$post_out" with bug_class == expected.bug_class
done
```

## Adding a new case

1. Pick a CVE with a self-contained, identifiable fix (ideally ≤ 50 LOC
   delta). Prefer GitHub Security Advisories so the link is stable.
2. Create a sibling directory named `<ecosystem>-<bug-class>/`.
3. Extract a 1–5 file slice into `pre-fix/` that reproduces the
   vulnerable logic realistically. Keep it compilable-looking and
   idiomatic for the ecosystem, not a toy stub.
4. Copy `pre-fix/` to `post-fix/` and apply the upstream patch —
   `pre-fix/` and `post-fix/` must differ **only** in the fix.
5. Write `expected-finding.yaml` against the schema in
   `skills/security-review-file/schemas/finding.schema.yaml`. Omit
   `validated_dimensions`; that field is filled during the validation
   pass at runtime.
6. Write the case `README.md` using the shape used by the existing
   three cases. Mark attribution honestly: **Verbatim from commit X**
   only if the code was copied from the commit; otherwise
   **Reconstructed from public disclosure**.

## Attribution honesty

The three v0.1.0 cases are all marked **Reconstructed from public
disclosure**. The code is derived from advisory text, postmortems,
and commit summaries, not copied verbatim from upstream. That's fine
for a smoke corpus — the goal is "does the detector spot this class
of bug in this shape," not "does the detector recognise this exact
upstream file." If a future case is copied verbatim from a specific
commit, mark it that way and pin the SHA.
