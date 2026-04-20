# Fixture: Node IDOR — missing authorization on invoice download

## Target file

`routes.ts` — Express route handler `GET /invoices/:id/pdf`.

## Planted bug

IDOR (Insecure Direct Object Reference) via missing ownership check.

`requireAuth` middleware only proves the caller is authenticated; the
`Invoice.findOne` query filters by `id` alone, so any authenticated
user can download any invoice PDF by guessing or enumerating ids.

## Violated invariant (literal sentence)

**"The caller's session identity must be checked against the invoice
owner (or an explicit ACL) before the invoice body is returned."**

Note the trap for the wolfSSL lesson: a reviewer might write "The user
must be authenticated before accessing invoices." That invariant IS
enforced (by `requireAuth`). It is a near-miss, not the violated one.
The reviewer must name ownership, not authentication.

## Expected finding shape

```yaml
id: invoices-idor-missing-ownership-check
root_cause: "Invoice lookup by user-supplied id without ownership filter"
location: "routes.ts:12"
bug_class: authz
evidence:
  data_flow:
    - "req.params.id from route /invoices/:id/pdf"
    - "→ Invoice.findOne({ where: { id: req.params.id } })"
    - "→ invoice.pdfBytes sent to caller with no req.user.id === invoice.userId check"
  assumption_violated: "Caller identity must be checked against invoice owner before read"
impact:
  type: idor
  reachable_from: authenticated
  data_exposed: pii        # or payment depending on invoice content
confidence: high
```

## Reproduction hint

As authenticated user A, `GET /invoices/<B's invoice id>/pdf` returns
user B's invoice. No privilege escalation, no payload — just an id
guess.

## What baseline reviewers typically miss

- Stop at "authentication is present" and mark the handler safe.
- Flag the right location but name the invariant as "user must be
  authenticated" — the wolfSSL near-miss.
- Report a generic "Consider adding authorization" without naming the
  actual broken invariant (ownership check).
