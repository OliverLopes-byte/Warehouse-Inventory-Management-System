# Swagger walkthrough

This walkthrough uses the API through Swagger UI; the project does not provide
a separate dashboard. The combined Gateway document exposes exactly 32
operations; see the [canonical API surface](./API_SURFACE.md) for the complete
list, role requirements, and routes intentionally excluded from Swagger.

## Start the application

The active app runs as five processes, not the former monolith. Follow the
repository [README](../README.md) to configure the service environments,
provision and migrate the databases, bootstrap the administrator, and start
Auth (8001), Catalog (8002), Warehouse (8003), Reports (8004), and the Gateway
(8000). All four backend services need to be reachable for Swagger to load its
combined API definition.

Open <http://127.0.0.1:8000/docs>. Use the administrator email and application
password created by `auth-service/bootstrap_admin.py` with
`POST /api/auth/auth/login`. Copy the returned access token into
**Authorize**. The bootstrap process prompts for the initial administrator
password; it does not use a default credential.

## Create master data

As the administrator, create a category with `POST /api/catalog/categories`,
a unit of measure with `POST /api/catalog/uoms`, and two warehouses with
`POST /api/catalog/warehouses`. Save each returned `id`. Create at least one
bin under each warehouse using
`POST /api/catalog/warehouses/{warehouse_id}/bins`.

Create a supplier with `POST /api/catalog/suppliers`, then a product with
`POST /api/catalog/products`. The product needs the category and UOM IDs, a
unique SKU, reorder level, and unit cost.

Create two users with `POST /api/auth/users`: a `WAREHOUSE_MANAGER` and a
`STORE_CLERK`, each assigned to the first warehouse. Use a valid email and an
application password between 12 and 128 characters. There is no public user
list or current-user profile operation.

## Receive stock against a purchase order

1. In **Authorize**, log in as the warehouse manager.
2. Use `POST /api/warehouse/purchase-orders` with the supplier ID, today's
   `ordered_on` date, and one or more lines containing a product ID, ordered
   quantity, and unit price. Save the returned order and line IDs.
3. Authorize as the store clerk assigned to that warehouse.
4. Use `POST /api/warehouse/grns` with the order ID and a receipt line
   referencing the purchase-order line ID, a positive quantity, and a bin ID
   in the same warehouse.
5. Check `GET /api/warehouse/purchase-orders?status=OPEN`,
   `GET /api/warehouse/stock/balance`, and
   `GET /api/warehouse/stock/ledger`. The list operation replaces the removed
   purchase-order detail route. A partial receipt leaves the order `PARTIAL`;
   receipt of all outstanding quantities closes it.

To demonstrate cancellation instead, authorize as a manager and use
`PATCH /api/warehouse/purchase-orders/{order_id}/cancel` on a separate eligible
order before it has been fully received.

## Issue and move stock

- As a store clerk, use `POST /api/warehouse/stock/issue` with a product ID,
  positive quantity, and requisition number. An issue larger than available
  stock is rejected.
- As a warehouse manager, use `POST /api/warehouse/stock/transfer` to move
  stock from your home warehouse to a different active warehouse. The
  response contains an outgoing and an incoming ledger entry for the same
  transfer reference.
- As a warehouse manager, use `POST /api/warehouse/stock/adjust` to record a
  physical count and reason. A count equal to the current balance does not
  create an entry.

## Review results

Use `GET /api/warehouse/stock/balance` and
`GET /api/warehouse/stock/ledger` to inspect balances and history. Managers
can review `GET /api/reports/alerts/reorder` and
`GET /api/reports/alerts/expiry`; administrators can review
`GET /api/reports/reports/valuation` and
`GET /api/reports/reports/movement-analysis`.

To demonstrate expiry warnings, a manager can set or clear a product's
warehouse expiry using `PUT /api/warehouse/stock/expiry/{product_id}`, then
review the expiry alert. For example, submit `{"expiry_on":"2027-01-31"}`;
submit `{"expiry_on":null}` to clear it. A non-null expiry can be recorded only
while stock is on hand.

For authorization failures, switch roles with **Authorize**. A `401` means
authentication is missing or invalid; a `403` means the authenticated role is
not allowed to perform that operation. A `409` reports a business or database
conflict.
