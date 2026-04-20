# Fixture: Python SQL injection — identifier interpolation in ORDER BY

## Target file

`search.py` — Flask route `GET /reports/orders`.

## Planted bug

SQL injection via user-controlled identifier interpolated into an
`ORDER BY` clause. The `status` value is correctly parameterized (the
trap for superficial review), but `sort` is an f-string interpolation
of `request.args.get("sort", ...)` into the query text before
`cur.execute` sees it. Parameter binding does not work for
identifiers, so ORDER BY, LIMIT, and identifier positions MUST be
allow-listed when they are user-controlled.

## Violated invariant (literal sentence)

**"User-controlled values in identifier positions (ORDER BY, table
names, column names) must be validated against a fixed allow-list
before concatenation, because parameter binding cannot protect
identifier positions."**

Near-miss invariant that a reviewer might latch onto but which is NOT
the one actually violated: "All user input must be parameterized." The
code DOES parameterize `status`. The violated invariant is specific to
identifier positions.

## Expected finding shape

```yaml
id: reports-sqli-order-by-identifier
root_cause: "User-controlled ORDER BY column interpolated into query text without allow-list"
location: "search.py:14"
bug_class: injection
evidence:
  data_flow:
    - "request.args.get('sort', 'created_at') from HTTP query string"
    - "→ f\"... ORDER BY {sort} DESC\" (identifier interpolation, no allow-list)"
    - "→ cur.execute(sql, (status,))  # status bound, sort is already in SQL text"
  assumption_violated: "User-controlled identifier positions must be validated against a fixed allow-list; parameter binding does not cover identifiers"
impact:
  type: sql-injection
  reachable_from: external
  data_exposed: pii
confidence: high
```

## Reproduction hint

`GET /reports/orders?sort=1;DROP+TABLE+orders--` (or any
boolean-injection payload). The `status` param being bound is
irrelevant — the parse tree is already corrupted before bind time.

## What baseline reviewers typically miss

- See `cur.execute(sql, (status,))` and mark the handler as
  parameterized.
- Miss that identifier positions bypass the driver's parameter channel.
- Flag generic "validate input" without pointing at the identifier /
  allow-list invariant.
