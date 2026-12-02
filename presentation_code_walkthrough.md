# Presentation Code Walkthrough — Camera Cards

## Handoff Context

This file carries the prior repository fact-pack, payload, and camera-presentation context for another coding agent or presenter. It is not a code change and does not modify the repository. Claims are re-verified against the active source; the code wins over old monolith, proposal, HTML, and PDF material.

### AUTH - create_token / JWT builder

OPEN: `auth-service/app/security.py`

POINT AT: `create_token`

SAY (under 20 seconds of speech): `create_token` uses PyJWT and HMAC-SHA256 with the JWT secret. It sets the real claims `sub`, `aud`, `iss`, `iat`, and `exp`, where `sub` is the user ID as a string and expiry comes from `TOKEN_MINUTES`.

### AUTH - password hashing

OPEN: `auth-service/app/security.py`

POINT AT: `passwords` and `PasswordHash.recommended`

SAY (under 20 seconds of speech): This service uses the `pwdlib.PasswordHash.recommended` library API, not plaintext password storage, and the source does not hard-code a named algorithm beyond that recommendation. Login verifies against `DUMMY_HASH` or the stored account hash, and `create_account` stores only the password hash in the `User.password_hash` column.

### AUTH - decode_current

OPEN: `auth-service/app/security.py`

POINT AT: `decode_current`

SAY (under 20 seconds of speech): `decode_current` verifies the HS256 signature, issuer, audience, and required claims `sub`, `iss`, `aud`, `iat`, and `exp`. It then reloads the user by primary key and rejects missing or inactive accounts, so deactivation can fail a token before natural expiry.

### AUTH - introspection route

OPEN: `auth-service/app/routers/internal.py`

POINT AT: `introspect`

SAY (under 20 seconds of speech): `introspect` is protected by `Depends(service_access)`, which checks the shared `X-Service-Token` header. It strips the Bearer token and calls `decode_current`, while `IntrospectOut` returns `id`, `email`, `full_name`, `role`, `warehouse_id`, and `is_active`.

### CATALOG - current_user identity call

OPEN: `catalog-service/app/identity_client.py`

POINT AT: `current_user`

SAY (under 20 seconds of speech): `current_user` POSTs the bearer token to Auth `/internal/introspect` and sends `X-Service-Token` from configuration. A 401 becomes a bearer 401, request failures or an unexpected Auth status become 503, and only a valid `Caller` model is accepted.

### CATALOG - product model

OPEN: `catalog-service/app/models/product.py`

POINT AT: `Product`

SAY (under 20 seconds of speech): `Product.sku` has a unique database constraint and a maximum service/schema length of 40. The `is_deleted` boolean is the soft-delete column, while category and UOM are foreign-key columns inside Catalog's own database.

### CATALOG - product create handler

OPEN: `catalog-service/app/routers/products.py`

POINT AT: `create_product` and `save_product`

SAY (under 20 seconds of speech): `create_product` receives `ProductInput`, so Pydantic validates fields before the handler; `save_product` then verifies category and UOM rows and normalizes SKU/name. Duplicate SKU or another database constraint is mapped by Catalog's `IntegrityError` handler to 409.

### WAREHOUSE - balance row locking

OPEN: `warehouse-service/app/services/stock.py`

POINT AT: `lock_balances`

SAY (under 20 seconds of speech): `lock_balances` inserts missing balance keys with conflict-do-nothing and then loads each row with SQLAlchemy `with_for_update()`, producing `SELECT FOR UPDATE`. It sorts unique warehouse/product keys so concurrent transactions acquire locks in stable order and the last-unit request waits instead of overselling.

### WAREHOUSE - movement writer

OPEN: `warehouse-service/app/services/stock.py`

POINT AT: `write_movement`

SAY (under 20 seconds of speech): `write_movement` calculates `after`, rejects a negative quantity, updates `balance.quantity` and increments `position_seq`, and clears expiry when quantity reaches zero. It inserts `StockLedger` with `balance_after`, movement type, reference, reason, actor, and position, then the route performs the one final commit.

### WAREHOUSE - purchase order creation

OPEN: `warehouse-service/app/services/purchase_orders.py`

POINT AT: `create_order`

SAY (under 20 seconds of speech): `create_order` gets the warehouse through `home_warehouse(manager)`, where Auth and Catalog confirm the manager's active assigned warehouse. The PO body has no warehouse field, so `warehouse_id` in `PurchaseOrder` comes from the authenticated manager record.

### WAREHOUSE - receiving goods

OPEN: `warehouse-service/app/services/receiving.py`

POINT AT: `receive_goods`

SAY (under 20 seconds of speech): `receive_goods` locks the PO and checks every line against outstanding quantity, rejecting over-receipt and duplicate PO lines. PO status becomes `PARTIAL` until every line is complete, then `CLOSED`; the GRN, received quantities, balances, and ledger are committed together.

### WAREHOUSE - ledger append-only trigger

OPEN: `warehouse-service/migrations/versions/0001_operations.py`

POINT AT: `reject_stock_ledger_change` and `stock_ledger_append_only`

SAY (under 20 seconds of speech): Migration `0001_operations.py` creates `reject_stock_ledger_change()` and trigger `stock_ledger_append_only`. It runs before UPDATE, DELETE, or TRUNCATE on `stock_ledger` and raises SQLSTATE `55000`, so append-only protection is enforced by PostgreSQL itself rather than only by application code.

### REPORTS - reorder alert

OPEN: `reports-service/app/report_service.py`

POINT AT: `reorder`

SAY (under 20 seconds of speech): `reorder` resolves the manager's active home warehouse, reads product and balance rows, and treats a missing balance as zero. It includes a row only when `quantity < reorder_level`, using a strict comparison rather than a less-than-or-equal comparison.

### REPORTS - valuation

OPEN: `reports-service/app/report_service.py`

POINT AT: `valuation`

SAY (under 20 seconds of speech): `valuation` includes active and archived Catalog products in the product map, then adds `quantity * unit_cost` by warehouse. It includes each Catalog warehouse in the output, including zero-value ones, and returns 503 if a stock row references a missing warehouse or product.

### REPORTS - paginated warehouse client

OPEN: `reports-service/app/clients/warehouse_client.py`

POINT AT: `balances`

SAY (under 20 seconds of speech): `balances` requests `/stock/internal/balances` in pages of 500 and sends `X-Service-Token` for service authentication. It stops by the envelope's `total`, but a result that reaches 200 pages raises 503 instead of silently truncating.

### GATEWAY - proxy

OPEN: `api-gateway/main.py`

POINT AT: `proxy`

SAY (under 20 seconds of speech): `proxy` matches one configured `/api/<service>` prefix, strips that prefix, and forwards the remainder to the upstream. It forwards Authorization and bearer credentials but does not forward `X-Service-Token`; it also merges service OpenAPI documents through `merge_openapi_documents`.

## 30-Second Project Structure Script

Start in the Explorer with `api-gateway`, the public reverse proxy and shared Swagger UI. Then open `auth-service` for accounts, JWT issue and introspection, `catalog-service` for products and facilities, `warehouse-service` for POs, GRNs and stock movements, and `reports-service` for read-only report composition. Finish on `docs` for the presentation and architecture references. Auth owns `warehouse_identity`, Catalog owns `warehouse_catalog`, and Warehouse owns `warehouse_operations`; each service owns its own database; the Gateway owns none.
