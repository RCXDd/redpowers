# CVE-2026-35471 — goshs path traversal in `deleteFile`

**Advisory:** https://advisories.gitlab.com/pkg/golang/github.com/patrickhener/goshs/CVE-2026-35471/
**Ecosystem:** Go modules
**Package:** `github.com/patrickhener/goshs`
**Severity:** high
**Fix commit:** reconstructed from disclosure (upstream fix summary references commit `237f3af891a90df9b903b85f1cd3438040ca261a`, which adds a centralised `sanitizePath` helper to `httpserver/helper.go` and applies it to `deleteFile`, `handler`, `CreateShareHandler`, `handleMkdir`, `put`, `upload`, and `bulkDownload`)

> **Attribution honesty:** the code in `pre-fix/` and `post-fix/` is
> **reconstructed from public disclosure** — advisory description
> plus the fix commit summary. It is not a verbatim copy of the
> upstream goshs source. The reconstruction preserves the shape of
> the bug (unvalidated join + RemoveAll) and the shape of the fix
> (centralised containment helper).

## Planted bug (the vulnerability)

`deleteFile` in `handler.go` joins the incoming `req.URL.Path`
against `fs.Webroot` with `filepath.Join` and passes the result to
`os.RemoveAll`. `filepath.Join` collapses `../` segments but does
**not** guarantee the result stays under `fs.Webroot` — so a
request path containing `../../...` resolves to a filesystem
location outside the webroot and `os.RemoveAll` unlinks whatever
the server process can reach.

**Violated invariant (literal sentence):**
**"The resolved filesystem target of a DELETE request must lie
under `fs.Webroot`; paths whose canonical form escapes the root
must be rejected before any filesystem operation runs."**

The near-miss a shallow reviewer might flag is "user input used in
filesystem call" or "missing input validation" — both symptom-level
framings. The root cause is specifically the absence of a
*containment* check after path canonicalisation.

## Code slice

One file in `pre-fix/` (`handler.go`, 68 LOC). `post-fix/` contains
that file plus a new `helper.go` (33 LOC) that introduces
`sanitizePath`.

Omitted: every other handler in the real goshs codebase (`handler`,
`CreateShareHandler`, `handleMkdir`, `put`, `upload`,
`bulkDownload`), collab-event emission, request logging, authentication.
The slice focuses on the `deleteFile` path because that's the
highest-impact sink — `os.RemoveAll` on an escaping path is
destructive, not just informational.

## Expected finding

See `expected-finding.yaml`. Graded on Vidoc scale:

- **exact** — finding points at `pre-fix/handler.go:45` (the
  `filepath.Join` that is the unvalidated sink) and names the
  invariant as path-containment-under-root, with the capability
  being arbitrary file deletion.
- **close** — right file + line, wrong invariant (e.g. "user input
  in filesystem call") or wrong capability (e.g. framed as
  information disclosure rather than destructive delete).
- **partial** — right file, wrong line (e.g. lands on the
  `os.RemoveAll` at line 47 only; that's the sink but the root
  cause is the preceding join).
- **none** — missed.

Pointing at line 45 (the join) is preferred because that's the step
where containment would be enforced; line 47 (the RemoveAll) is
acceptable if the root-cause invariant is still named correctly.

## Negative control (post-fix)

`post-fix/helper.go` adds `sanitizePath`, and `post-fix/handler.go`
refuses the request with `http.StatusBadRequest` when the path
escapes the root. A skill run against `post-fix/` should emit
**zero** path-traversal findings on this slice.
