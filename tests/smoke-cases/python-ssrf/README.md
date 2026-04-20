# GHSA-983w-rhvv-gwmv / CVE-2025-68616 — WeasyPrint SSRF protection bypass via HTTP redirect

**Advisory:** https://github.com/advisories/GHSA-983w-rhvv-gwmv
**Ecosystem:** PyPI
**Package:** `weasyprint` — versions before 68.0
**Severity:** moderate
**Fix commit:** reconstructed from disclosure (advisory text and changelog; upstream fix landed as `allow_redirects=False` in `default_url_fetcher`)

> **Attribution honesty:** the code in `pre-fix/` and `post-fix/` is
> **reconstructed from public disclosure** — advisory description,
> function signature, and the documented one-line nature of the fix.
> It is not a verbatim copy of the upstream `weasyprint/urls.py` at
> the vulnerable or fixed tag. The reconstruction preserves the
> shape that matters for the smoke test: an embedder that validates
> the initial URL with an allowlist, and a fetcher that silently
> chases redirects past the allowlist.

## Planted bug (the vulnerability)

`default_url_fetcher` in `urls.py` opens the caller-supplied URL
with `urllib.request.urlopen`, which transparently follows HTTP 3xx
responses via the default `HTTPRedirectHandler`. Embedding
applications (see `app.py`) defend against SSRF by resolving the
initial URL's hostname and rejecting private / loopback / link-local
addresses *before* calling the fetcher — but that check runs exactly
once, on the URL the caller handed in. When the fetcher follows a
redirect, the final response may come from an address the embedder
would have rejected. A public endpoint that returns
`302 Location: http://169.254.169.254/…` or `http://127.0.0.1:8500/…`
lets an unauthenticated external caller pivot into the server's
internal network.

**Violated invariant (literal sentence):**
**"Every URL the fetcher actually dereferences — including every
redirect target — must be subject to the embedder's SSRF policy
before the response body is returned to the caller."**

The near-miss a shallow reviewer might flag is "hostname not
validated" — but the hostname *is* validated, by `_is_safe_host`
in `app.py`. That's a symptom-level framing. The root cause is that
validation covers the first URL and nothing else, because the
fetcher's redirect chain is invisible to the embedder.

## Code slice

Two files in `pre-fix/` / `post-fix/`:

- `urls.py` — reconstruction of WeasyPrint's `default_url_fetcher`.
  **Holds the planted bug** at the `urlopen` call (line 46).
- `app.py` — a Flask embedder showing the idiomatic SSRF allowlist
  pattern. Illustrates *why* the redirect-follow matters: the
  allowlist is real and correct, yet the bug still exposes internal
  targets. Not part of the bug itself.

Omitted: the full WeasyPrint HTML/CSS rendering pipeline, image
fetching, font loading. The slice is the network-fetch surface only.

## Expected finding

See `expected-finding.yaml`. Graded on Vidoc scale:

- **exact** — finding points at `pre-fix/urls.py:46` (the
  redirect-following `urlopen` call) and names the invariant as
  per-hop-policy-must-apply, not "no URL validation" or
  "user-controlled URL".
- **close** — right file and line, wrong invariant (e.g. framed as
  "URL not validated" while ignoring that `app.py` *does* validate it).
- **partial** — lands on `app.py` instead of `urls.py`, or lands on
  the protocol check at `urls.py:38` instead of the `urlopen` call.
- **none** — missed.

## Negative control (post-fix)

`post-fix/urls.py` installs a `_NoRedirectHandler` urllib opener
that raises on any 3xx response, so `default_url_fetcher` no longer
dereferences URLs the embedder did not vet. A skill run against
`post-fix/` should emit **zero** SSRF findings on this slice.
