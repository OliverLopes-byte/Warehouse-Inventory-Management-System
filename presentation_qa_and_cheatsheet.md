# Presentation Q&A and Cheat Sheet

## Handoff Context

This deliverable includes the repository-context prompt, the fact-pack prompt, and the presentation-qa prompt so it can be handed to another coding agent. It intentionally uses active source files and real function names; proposal or historical documentation does not override code.

## One-Page Cheat Sheet

### API Gateway

**Job:** Route public HTTP requests to the four backend services and merge their OpenAPI documents into one Swagger page.

**Important files**
- `api-gateway/main.py` — lifespan HTTP client, combined Swagger/OpenAPI, security headers, proxy, and public health.
- `api-gateway/app/config.py` — host, port, timeout, and four upstream URLs.
- `api-gateway/tests/test_openapi.py` — OpenAPI merge and public-routing checks.
- `api-gateway/static/` — vendored Swagger assets.

**Open on camera**
1. `api-gateway/main.py` — `proxy`; prefix stripping and upstream forwarding.
2. `api-gateway/main.py` — `merge_openapi_documents`; combined paths and component rewrites.

### Auth

**Job:** Own user credentials and identities, issue JWTs, introspect active accounts, and enforce admin-only user writes.

**Important files**
- `auth-service/app/security.py` — password hashing, JWT issue/decode, role checks, and service token check.
- `auth-service/app/routers/auth.py` — login and current identity.
- `auth-service/app/routers/users.py` — list/create/deactivate users.
- `auth-service/app/accounts_service.py` — warehouse validation and account create/deactivate rules.
- `auth-service/app/routers/internal.py` — token introspection endpoint.

**Open on camera**
1. `auth-service/app/security.py` — `create_token`; HS256 claims.
2. `auth-service/app/security.py` — `decode_current`; signed claims plus live active-user reload.
3. `auth-service/app/routers/internal.py` — `introspect`; bearer token with shared service credential.

### Catalog

**Job:** Own master data and expose internal reference lookups for products, suppliers, warehouses, and bins.

**Important files**
- `catalog-service/app/identity_client.py` — caller introspection and role dependencies.
- `catalog-service/app/routers/products.py` — product search/create/update/archive.
- `catalog-service/app/models/product.py` — product columns and soft-delete/unique SKU constraints.
- `catalog-service/app/routers/internal.py` — trusted service lookup endpoints.
- `catalog-service/app/catalog_service.py` — required-row, save, and pagination helpers.

**Open on camera**
1. `catalog-service/app/identity_client.py` — `current_user`; Auth HTTP call and 503 mapping.
2. `catalog-service/app/routers/products.py` — `create_product` and `save_product`.
3. `catalog-service/app/models/product.py` — `Product`; unique SKU and `is_deleted`.

### Warehouse

**Job:** Own purchases, receipts, stock balances, append-only movements, and stock-scope authorization.

**Important files**
- `warehouse-service/app/services/stock.py` — row locking, ledger writes, and warehouse scope.
- `warehouse-service/app/services/purchase_orders.py` — create orders and close/cancel transitions.
- `warehouse-service/app/services/receiving.py` — receipt transaction.
- `warehouse-service/app/routers/inventory.py` — issue, transfer, adjust, balance, and ledger routes.
- `warehouse-service/migrations/versions/0001_operations.py` — tables, constraints, and ledger trigger.

**Open on camera**
1. `warehouse-service/app/services/stock.py` — `lock_balances`; sorted keys and `SELECT FOR UPDATE`.
2. `warehouse-service/app/services/stock.py` — `write_movement`; balance/ledger update before commit.
3. `warehouse-service/app/services/receiving.py` — `receive_goods`; outstanding check and PO status transition.

### Reports

**Job:** Compose read-only report data from Catalog and Warehouse without owning a database or writing stock.

**Important files**
- `reports-service/app/report_service.py` — reorder, expiry, valuation, and movement calculations.
- `reports-service/app/clients/warehouse_client.py` — internal balance and issue-total reads.
- `reports-service/app/clients/catalog_client.py` — product and warehouse reference reads.
- `reports-service/app/identity_client.py` — caller introspection.
- `reports-service/app/reports.py` — report routes and role dependencies.

**Open on camera**
1. `reports-service/app/report_service.py` — `reorder`; strict threshold and home warehouse.
2. `reports-service/app/report_service.py` — `valuation`; quantity-times-cost.
3. `reports-service/app/clients/warehouse_client.py` — `balances`; paged internal reads.

## Under-60-Seconds: Last-Unit Concurrency

When two issue requests target the same last unit, each handler calls `lock_balances`, which first creates missing balance rows and then selects each existing row with `with_for_update()`; the implementation sorts the keys so transactions request database row locks in a stable order. Because PostgreSQL `SELECT FOR UPDATE` makes the second transaction wait, it reloads the now-updated quantity and `write_movement` checks `after = balance.quantity + delta`; if it is negative, it raises 409 before ledger insertion or commit. The winning request updates the balance, increments `position_seq`, may clear expiry, inserts the ledger row with `balance_after`, and commits once; the losing request rolls back and leaves both the balance and append-only ledger unchanged.

## Ten Guide Questions

1. **Why microservices instead of a monolith?** The active code separates user identity, master data, warehouse operations, reporting, and public routing. The split lets each owning service migrate and validate its own records, while keeping POs, GRNs, balances, and ledger entries together in Warehouse. This is a teaching-oriented local implementation, not a monolith merged across databases.

2. **Why introspect instead of decoding the JWT locally?** Catalog, Warehouse, and Reports call Auth's `/internal/introspect` endpoint for protected requests. The Auth service validates signature, issuer, audience, required claims, and expiry, reloads the user, and rejects inactive accounts; this means deactivation takes effect before token expiry. The callers also validate the shared `X-Service-Token`.

3. **Why does the warehouse come from the user record and not the request body?** A warehouse manager or clerk has `warehouse_id` in the Auth `User` record, and Warehouse calls `home_warehouse` through Catalog. PO, GRN, issue, and balance scope functions use that server-side assignment, preventing callers from selecting another warehouse as an identity claim in JSON.

4. **How does the append-only ledger trigger work?** Migration `0001_operations.py` creates `reject_stock_ledger_change()` and the `stock_ledger_append_only` trigger. It fires before UPDATE, DELETE, or TRUNCATE and raises PostgreSQL SQLSTATE `55000` with “Stock ledger rows are append-only”; normal application writes insert only.

5. **Why does a transfer write two ledger rows with one reference?** `TransferOut` and `TransferIn` are separate stock legs, so each warehouse needs its own ledger entry. `transfer()` creates one UUID `reference_id`, passes it to both `write_movement()` calls, and commits only after both rows and balances succeed.

6. **What happens when a downstream service is down?** Current-user calls map Auth request failures to 401 for invalid identity or 503 for Auth outages. Warehouse and Reports map Catalog or Warehouse HTTP failures to 503, and the Gateway maps upstream connection or timeout failures to 503. Internal response credentials or malformed data are fail-closed where coded.

7. **How is transaction rollback proven?** Warehouse handlers keep PO/GRN/balance/ledger changes in one SQLAlchemy session and commit only at the end of the operation. Failed validation happens before writes or raises before commit; database/session tests show failed moves or transfers do not leave partial stock or ledger changes.

8. **Why can't GRNs exceed outstanding quantities?** `receive_goods()` locks the PO, maps its PO items, validates each PO item belongs to the order, rejects duplicate PO lines, and compares `line.qty` with `po_item.outstanding_qty`. Any exceedance returns 409, preventing over-receipt and maintaining the received-quantity constraint.

9. **How are role checks enforced per service?** Auth, Catalog, Warehouse, and Reports use FastAPI dependencies created by `require_roles()` or named aliases such as `Admin`, `Manager`, and `Clerk`. The dependency introspects the current account and returns 403 when `user.role` is not allowed. The route's role dependency runs before its handler.

10. **What would I add next?** I would add idempotency keys for retries of create and movement operations, lot/batch expiry with FEFO and lot-level ledger detail, and weighted-average costing instead of the current static `unit_cost` valuation. These additions would require explicit unique/replay rules and migration of stock costing data.
