# Missing Authorization (IDOR via unchecked ownership)

**Bug class:** authz
**Typical impact:** IDOR — authenticated users read or mutate resources belonging to other users.

## Anti-Pattern

A request handler loads a resource by an id taken directly from the request (route param, query string, or body) and returns or mutates it without verifying that the caller owns or is otherwise authorized for that specific resource. Authentication is present — the caller is logged in — but the check stops there. The violated invariant: **the caller's identity must be checked against the resource's owner (or an explicit ACL) before the resource is read or written**. Being authenticated is not the same as being authorized for this row.

## Detection Heuristic

1. Handler calls `findOne`, `findByPk`, `get`, `findUnique`, or equivalent with an id sourced from `req.params`, `req.query`, or `req.body`, and the query filter contains **only** that id — no `userId`, `ownerId`, `tenantId`, or similar.
2. Handler dereferences the loaded row and returns it (or calls `.update` / `.destroy` on it) without any intervening comparison against `req.user.id` (or the session user).
3. Route-level middleware in the same file only asserts authentication (`requireAuth`, `isLoggedIn`) — it does not take the resource id and confirm ownership.
4. No call to an authorization library (`casl`, `oso`, `accesscontrol`, a `can(...)` helper, a policy object) anywhere in the handler.
5. Route path contains a user-controllable id segment (`/orders/:id`, `/users/:userId/...`) and the handler does not re-scope the query by the session user.
6. If a role check exists, it is coarse (`if (user.role !== 'admin')`) and does not refine to per-resource ownership for non-admins.
7. `include`/`join` loads related rows without an ownership predicate on the join table.

## Vulnerable Example

```ts
// src/routes/orders.ts
import { Router } from "express";
import { Order } from "../models/Order";
import { requireAuth } from "../middleware/auth";

const router = Router();

// VULNERABLE: `requireAuth` only proves the caller is logged in.
// The query filters by id alone — any authenticated user can read any order
// by guessing or enumerating ids. Invariant violated: caller identity must
// be checked against order.userId before returning the row.
router.get("/orders/:id", requireAuth, async (req, res) => {
  const order = await Order.findOne({ where: { id: req.params.id } });
  if (!order) return res.status(404).end();
  return res.json(order);
});

export default router;
```

## Fixed Example

```ts
// src/routes/orders.ts
import { Router } from "express";
import { Order } from "../models/Order";
import { requireAuth } from "../middleware/auth";

const router = Router();

// Scope the query by the session user so a non-owning caller gets 404,
// not the row. 404 (not 403) avoids leaking existence of others' orders.
router.get("/orders/:id", requireAuth, async (req, res) => {
  const order = await Order.findOne({
    where: { id: req.params.id, userId: req.user.id },
  });
  if (!order) return res.status(404).end();
  return res.json(order);
});

export default router;
```

## Common False Positives

- **Route-level policy decorator / guard one or two directories up.** Some stacks attach `@Authorize('order:read:own')` at the controller class or mount the route behind `router.use(enforceOwnership)`. Requires a cross-file check before flagging.
- **Legitimately public resources.** Public product catalog, published blog posts, shared invite links — reading by id is intended.
- **Admin-only endpoints.** If the route is mounted under `/admin/*` behind a role guard, broad `findOne` by id is expected; the authorization decision is the role, not the ownership.
- **Multi-tenant frameworks with row-level security.** Postgres RLS or a tenant-scoped ORM wrapper may enforce the filter at the DB layer. Check for `SET app.current_user` / tenant middleware before flagging.
- **Read of a resource the caller created in the same request.** E.g. fetching the just-inserted row by returned id inside a transaction.

## What the Detection Subagent Should Output

```yaml
- id: orders-idor-by-id
  root_cause: "Order lookup by user-supplied id without ownership filter"
  location: "src/routes/orders.ts:12"
  bug_class: authz
  evidence:
    data_flow:
      - "req.params.id from route /orders/:id"
      - "→ Order.findOne({ where: { id: req.params.id } })"
      - "→ row returned to caller with no check that req.user.id === order.userId"
    assumption_violated: "Caller identity must be checked against resource owner before read"
  impact:
    type: idor
    reachable_from: authenticated
    data_exposed: pii
  confidence: high
```
