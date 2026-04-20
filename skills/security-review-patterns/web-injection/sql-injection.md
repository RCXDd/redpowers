# SQL Injection

**Bug class:** injection
**Typical impact:** Data exfiltration, authentication bypass via tautology, row/column tampering; on some databases RCE via UDFs, `COPY ... FROM PROGRAM`, or `xp_cmdshell`.

## Anti-Pattern

A SQL statement is built by concatenating or interpolating untrusted input into the query string before it reaches the driver. The driver never sees the input as a distinct parameter — it sees it as part of the query text — so quoting, comments, stacked statements, and boolean tautologies become part of the parse tree. The violated invariant: **untrusted values must cross the driver boundary as parameters, not as lexical tokens of the query**. Manual escaping is not a substitute; parameterization is.

## Detection Heuristic

1. Query text built with f-string, `%` formatting, `.format()`, or `+` concatenation where one of the interpolated names traces back to `request.args`, `request.form`, `request.json`, `request.GET`, a Flask/FastAPI path/query param, or a DRF serializer field that isn't a typed choice.
2. `cursor.execute(query)` or `cursor.executemany(query)` called with a single argument where `query` was built as above — i.e. no second `params` argument.
3. ORM escape hatches: Django `Model.objects.raw(f"...")` or `.extra(where=[f"..."])`, SQLAlchemy `text(f"...")` or `engine.execute(f"...")`, Peewee `SQL(f"...")`, without a `params=` / bindparams argument.
4. String-built `ORDER BY`, `LIMIT`, or identifier (`FROM {table}`) where the interpolated value is not whitelisted against a fixed set — parameter binding does not work for identifiers, so this is injectable even when "the rest of the query uses placeholders".
5. Manual quoting attempts: `"'" + value.replace("'", "''") + "'"`. Almost always bypassable (backslash, Unicode, `\N`, encoding round-trips) and a strong tell.
6. `psycopg2.sql.SQL` used with `.format(Identifier(user_input))` without validating `user_input` against an allowlist.
7. A helper named `build_query`, `make_where`, `dynamic_filter` that accepts user keys/values and returns a string — trace the return into `execute`.

## Vulnerable Example

```python
# app/search.py
from flask import request
from .db import get_conn

# VULNERABLE: `name` is interpolated into the SQL text before the driver sees
# it, so an input like  ' OR 1=1 --  turns the WHERE clause into a tautology.
# Invariant violated: untrusted values must reach the driver as bound
# parameters, not as part of the query string.
def search_users():
    name = request.args.get("name", "")
    sql = f"SELECT id, email FROM users WHERE name = '{name}'"
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()
```

## Fixed Example

```python
# app/search.py
from flask import request
from .db import get_conn

# Parameterized: the driver sends the query and the value on separate
# channels, so quoting / comments / stacked statements in `name` cannot
# change the parse tree.
def search_users():
    name = request.args.get("name", "")
    sql = "SELECT id, email FROM users WHERE name = %s"
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (name,))
        return cur.fetchall()
```

## Common False Positives

- **Constant interpolation of a server-controlled identifier.** `cur.execute(f"SELECT * FROM {table}", params)` where `table` is looked up from a fixed `{"orders", "invoices"}` allowlist. Still worth a second look (drift risk), but not injection as written.
- **`.raw()` / `text()` with proper bound params.** Django `Model.objects.raw("SELECT ... WHERE id = %s", [user_id])` and SQLAlchemy `text("... :id").bindparams(id=user_id)` are safe — the second argument is what matters, not the presence of `raw`.
- **Admin / migration tooling explicitly documented as trusted-input-only** (CLI scripts, one-off data fixes run by operators on a trusted shell).
- **Query builders that emit parameterized SQL under the hood.** `Q(name=name)`, `.filter(name=name)`, `select().where(col == name)` — these do not concatenate even though the call site looks like it does.
- **String built from a typed enum / choice field** validated by a serializer before it reaches the query — the surface is still the allowlist, not the SQL.
- **Partial parameterization (false negative).** A query that binds SOME values via `%s` / `?` / `$1` parameter placeholders does NOT protect OTHER interpolated positions. Seeing a bind tuple or parameter list is NOT proof the query is safe. Check every interpolated position independently — especially identifier positions (table names, column names, ORDER BY clauses) which cannot use bind parameters and are routinely overlooked.

## What the Detection Subagent Should Output

```yaml
- id: users-search-sqli-name
  root_cause: "User-controlled `name` interpolated into SQL string before execute()"
  location: "app/search.py:9"
  bug_class: injection
  evidence:
    data_flow:
      - "request.args.get('name') from HTTP query string"
      - "→ f\"... WHERE name = '{name}'\" (string interpolation)"
      - "→ cur.execute(sql)  # single-argument form, no bound params"
    assumption_violated: "Untrusted values must reach the driver as bound parameters, not as query text"
  impact:
    type: sql-injection
    reachable_from: unauthenticated
    data_exposed: full-table
  confidence: high
```
