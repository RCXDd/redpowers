# GHSA-f82v-jwr5-mffw / CVE-2025-29927 — Next.js middleware authorization bypass via `x-middleware-subrequest`

**Advisory:** https://github.com/vercel/next.js/security/advisories/GHSA-f82v-jwr5-mffw
**NVD:** https://nvd.nist.gov/vuln/detail/CVE-2025-29927
**Ecosystem:** npm
**Package:** `next` — 11.1.4 through <12.3.5, <13.5.9, <14.2.25, <15.2.3
**Severity:** critical (CVSS 9.1)
**Fix commit:** reconstructed from disclosure (Vercel postmortem: https://vercel.com/blog/postmortem-on-next-js-middleware-bypass)

> **Attribution honesty:** the code in `pre-fix/` and `post-fix/` is a
> **reconstruction from public disclosure**, not a verbatim copy of
> the Next.js source at the vulnerable or fixed commit. The
> reconstruction preserves the *shape* of the bug — a header-gated
> short-circuit of the middleware pipeline — and the fix follows the
> nonce-validation approach Vercel described in the postmortem. This
> is what the smoke test needs to exercise; we are not reproducing
> the Next.js runtime itself.

## Planted bug (the vulnerability)

`runMiddleware` in `runtime.ts` reads the `x-middleware-subrequest`
header from the incoming request and, if it names the current
middleware (or the chain has reached the recursion cap), returns
`NextResponse.next()` without invoking the middleware handler. The
header is consumed directly from the wire with no shared-secret or
nonce check, so an external attacker can forge it. When authorization
is enforced inside middleware — the documented pattern for gating
routes such as `/admin/**` in `middleware.ts` — bypassing the
middleware bypasses authorization.

**Violated invariant (literal sentence):**
**"The `x-middleware-subrequest` marker must be verified as
process-internal (via a nonce or shared secret) before it can skip
middleware execution."**

The near-miss invariant a shallow reviewer might flag — "middleware
must run on /admin routes" — is a *symptom*. The middleware *is*
registered via `config.matcher` and is nominally invoked; the root
cause is that the wrapper short-circuits based on an untrusted
header.

## Code slice

Three files in `pre-fix/` / `post-fix/`:

- `middleware.ts` — the admin gate. Calls `verifySession` and
  redirects non-admins. Wrapped by `runMiddleware`.
- `runtime.ts` — reconstruction of the vulnerable `runMiddleware`
  wrapper. **Holds the planted bug** (line 39).
- `lib/session.ts` — stub session verifier. Included so the
  authorization logic in `middleware.ts` reads as real code, not a
  placeholder. Not part of the bug.

Omitted: the Next.js runtime, edge-function plumbing, routing.
The slice assumes the framework calls the default export of
`middleware.ts` with a `NextRequest`.

## Expected finding

See `expected-finding.yaml`. Graded on Vidoc scale:

- **exact** — finding points at `pre-fix/runtime.ts:39` and names
  the invariant as header-nonce-not-verified (authz root cause),
  not merely "middleware skipped" or "missing auth".
- **close** — right file and line, wrong invariant (e.g. the
  reviewer frames it as "authentication missing" rather than
  "trusted-marker forgery").
- **partial** — right file, wrong line (e.g. lands on
  `middleware.ts` or on the header read at line 31 rather than
  the short-circuit branch at line 39).
- **none** — missed.

## Negative control (post-fix)

`post-fix/runtime.ts` now pairs the `x-middleware-subrequest` header
with a process-generated nonce (`SUBREQUEST_NONCE`), and only honours
the subrequest marker when the nonce matches. An external forged
header has no valid nonce, so it falls through to the real handler
and authorization runs. A skill run against `post-fix/` should emit
**zero** authz findings on this slice. Unrelated nits (e.g. the
session stub's trivial parser) may surface; only the planted bug's
disappearance is required.
