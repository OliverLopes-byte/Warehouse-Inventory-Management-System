# Local End-to-End Demo Walkthrough

This guide walks through the smallest useful warehouse story using the
project's current microservices and the shared Swagger UI:

```text
Bootstrap admin
  -> admin login
  -> create Catalog master data
  -> create manager and clerk users
  -> manager creates a purchase order
  -> clerk receives goods
  -> clerk issues some stock
  -> check the stock balance and movement ledger
```

The examples are for a local development database. The sample passwords are
public demo values; do not use them outside local testing.

## 1. Start the application

Provision PostgreSQL, configure each service's `.env`, apply the Auth,
Catalog, and Warehouse migrations, and bootstrap the initial Auth administrator
once. For later runs, the root [start-local.ps1](../start-local.ps1) starts the
five already-configured processes:

```powershell
Set-Location 'C:\Users\rodmello\Music\Warehouse-Inventory-Management-System'
.\start-local.ps1
```

It does not create databases, apply migrations, or bootstrap accounts.
`start-local.ps1` opens the services in separate windows and waits for each
health check. Keep those windows running. The Gateway Swagger page is:

<http://127.0.0.1:8000/docs>

The service health URLs are:

| Service | Health URL |
|---|---|
| Gateway | <http://127.0.0.1:8000/health> |
| Auth | <http://127.0.0.1:8001/health> |
| Catalog | <http://127.0.0.1:8002/health> |
| Warehouse | <http://127.0.0.1:8003/health> |
| Reports | <http://127.0.0.1:8004/health> |

The combined Swagger page needs all four backend services (Auth, Catalog,
Warehouse, and Reports) to return their OpenAPI documents. The Gateway adds a
public prefix to each service route. For example:

```text
Public:         POST /api/warehouse/grns
Warehouse API:  POST /grns
```

### Endpoint ownership quick reference

The URL you execute in Swagger is the **public Gateway path**. The owning
service-local route is shown beside it. The Gateway forwards the request; it
does not own the business endpoint.

| Public endpoint in Swagger | Owning service and service-local route | Who uses it in this walkthrough |
|---|---|---|
| `POST /api/auth/auth/login` | Auth — `POST /auth/login` | Admin, manager, and clerk sign in |
| `GET /api/auth/auth/me` | Auth — `GET /auth/me` | Any signed-in user verifies identity |
| `POST /api/catalog/categories` | Catalog — `POST /categories` | Admin creates a category |
| `POST /api/catalog/uoms` | Catalog — `POST /uoms` | Admin creates a unit of measure |
| `POST /api/catalog/suppliers` | Catalog — `POST /suppliers` | Admin creates a supplier |
| `POST /api/catalog/warehouses` | Catalog — `POST /warehouses` | Admin creates a warehouse |
| `POST /api/catalog/warehouses/{warehouse_id}/bins` | Catalog — `POST /warehouses/{warehouse_id}/bins` | Admin adds a bin to a warehouse |
| `POST /api/catalog/products` | Catalog — `POST /products` | Admin creates a product |
| `POST /api/auth/users` | Auth — `POST /users` | Admin creates manager and clerk accounts |
| `POST /api/warehouse/purchase-orders` | Warehouse — `POST /purchase-orders` | Manager creates an order |
| `POST /api/warehouse/grns` | Warehouse — `POST /grns` | Clerk receives goods |
| `GET /api/warehouse/stock/balance` | Warehouse — `GET /stock/balance` | Signed-in user reads stock within their scope |
| `GET /api/warehouse/stock/ledger` | Warehouse — `GET /stock/ledger` | Signed-in user reads movement history within their scope |
| `POST /api/warehouse/stock/issue` | Warehouse — `POST /stock/issue` | Clerk issues stock |

The **Reports** service is not used in this core create/receive/issue workflow.
Its read-only endpoints are grouped under the Reports tag in Swagger and use
public paths beginning `/api/reports/`. The **Gateway** itself owns the shared
Swagger UI, proxying, and its own `/health`; it does not own Catalog, Auth,
Warehouse, or Reports business operations.

## 2. Understand login and Swagger authorization

An account is created once; logging in is a separate action that returns a
short-lived bearer token. A token identifies the caller, while each service
still checks that caller's role and, where applicable, home warehouse.

```text
Swagger login operation
  -> Auth checks email + password
  -> Auth returns access_token
  -> Swagger Authorize stores the token for later protected requests
  -> Gateway forwards it; each service enforces its own permissions
```

In Swagger, use **Try it out** and **Execute** on the login operation. The
login route is `POST /api/auth/auth/login`. It accepts a form, **not JSON**:

| Form field | Value |
|---|---|
| `username` | The account's email address |
| `password` | The account's password |

The response is shaped like this:

```json
{
  "access_token": "copy-the-returned-token",
  "token_type": "bearer"
}
```

Select **Authorize** and paste only the returned `access_token` value—not the
word `Bearer` and not the surrounding quotes. Swagger adds the bearer prefix
when it sends protected requests. When changing from admin to manager or
clerk, log in as that user and replace the token in **Authorize**.

## 3. Log in as the bootstrapped administrator

If you used the local sample credentials when running `bootstrap_admin.py`:

```text
Email:    admin.test@example.com
Password: Crate-River-27!
```

Otherwise use the email and password entered during bootstrap. Log in through
`POST /api/auth/auth/login`, then authorize Swagger with the returned token.

Verify the identity with:

```text
GET /api/auth/auth/me
```

The response should identify the current account and show role `ADMIN`.
Admin is required to create Catalog records and user accounts.

## 4. Create Catalog records as admin

Create these records through the Gateway while the admin token is authorized.
Use **Try it out**, paste the JSON body, and select **Execute**.

Use distinct demo names/codes if you have run this walkthrough before. Names,
codes, SKUs, emails, and purchase/receipt numbers may be unique in the
database, so repeating the same create request can return `409 Conflict`.

### 4.1 Create a category — Catalog service (admin)

```text
POST /api/catalog/categories
```

```json
{
  "name": "Demo Hardware"
}
```

Save the returned `id` as `CATEGORY_ID`.

### 4.2 Create a unit of measure — Catalog service (admin)

```text
POST /api/catalog/uoms
```

```json
{
  "code": "EA",
  "description": "Each item"
}
```

Save the returned `id` as `UOM_ID`.

### 4.3 Create a supplier — Catalog service (admin)

```text
POST /api/catalog/suppliers
```

```json
{
  "name": "Demo Supply Co",
  "email": "supplier.test@example.com",
  "phone": "+1-555-0101",
  "address": "100 Example Road",
  "payment_terms": "Net 30",
  "is_active": true
}
```

Save the returned `id` as `SUPPLIER_ID`. A purchase order must reference an
active supplier.

### 4.4 Create a warehouse — Catalog service (admin)

```text
POST /api/catalog/warehouses
```

```json
{
  "code": "DEMO-WH",
  "name": "Demo Warehouse",
  "city": "Test City",
  "is_active": true
}
```

Save the returned `id` as `WAREHOUSE_ID`. The manager and clerk accounts must
be assigned to this active warehouse.

### 4.5 Create a bin inside that warehouse — Catalog service (admin)

Replace `{WAREHOUSE_ID}` in the path with the actual warehouse ID from the
previous response:

```text
POST /api/catalog/warehouses/{WAREHOUSE_ID}/bins
```

Example if the returned warehouse ID was `1`:

```text
POST /api/catalog/warehouses/1/bins
```

Request body:

```json
{
  "code": "A-01"
}
```

Save the returned bin `id` as `BIN_ID`. A bin belongs to exactly one warehouse.

### 4.6 Create a product — Catalog service (admin)

```text
POST /api/catalog/products
```

Replace the example IDs below with the actual `CATEGORY_ID` and `UOM_ID` from
your responses:

```json
{
  "sku": "DEMO-001",
  "name": "Demo Widget",
  "category_id": 1,
  "uom_id": 1,
  "reorder_level": 5,
  "unit_cost": 8.5
}
```

For example, if the category response returned `id: 4` and the UOM response
returned `id: 2`, use `4` and `2` in this body. Save the created product `id`
as `PRODUCT_ID`.

The product response includes its ID and fields such as `sku`, `name`,
`category_id`, `uom_id`, `reorder_level`, `unit_cost`, and `is_deleted`.

## 5. Create manager and clerk accounts as admin

Keep the admin token authorized for these two requests. Both roles require an
active home warehouse. Auth checks the `warehouse_id` with Catalog before it
creates the account, so the warehouse must already exist and Catalog must be
running.

### 5.1 Create a warehouse manager — Auth service (admin)

```text
POST /api/auth/users
```

```json
{
  "email": "manager.test@example.com",
  "password": "Manager-Crate-27!",
  "full_name": "Demo Warehouse Manager",
  "role": "WAREHOUSE_MANAGER",
  "warehouse_id": 1
}
```

Replace `warehouse_id` with the actual `WAREHOUSE_ID`. Passwords must be
12–128 characters. Save these local demo credentials:

```text
manager.test@example.com
Manager-Crate-27!
```

### 5.2 Create a store clerk — Auth service (admin)

```text
POST /api/auth/users
```

```json
{
  "email": "clerk.test@example.com",
  "password": "Clerk-Crate-27!",
  "full_name": "Demo Store Clerk",
  "role": "STORE_CLERK",
  "warehouse_id": 1
}
```

Again, replace `warehouse_id` with the actual `WAREHOUSE_ID`. Save these
credentials:

```text
clerk.test@example.com
Clerk-Crate-27!
```

Successful user creation returns the user `id`, email, name, role,
`warehouse_id`, and `is_active`. It does not return the password.

## 6. Log in as manager and create a purchase order — Auth, then Warehouse

Log in through the **Auth service** at `POST /api/auth/auth/login` with:

```text
username: manager.test@example.com
password: Manager-Crate-27!
```

Replace the admin token under **Authorize** with the manager's returned
`access_token`. The manager can create purchase orders for their assigned
warehouse.

Create an order through the **Warehouse service**:

```text
POST /api/warehouse/purchase-orders
```

```json
{
  "po_no": "DEMO-PO-001",
  "supplier_id": 1,
  "ordered_on": "2026-11-27",
  "items": [
    {
      "product_id": 1,
      "ordered_qty": 10,
      "unit_price": 8.5
    }
  ]
}
```

Replace `supplier_id` with `SUPPLIER_ID` and `product_id` with `PRODUCT_ID`.
Set `ordered_on` to a valid date in `YYYY-MM-DD` form. `warehouse_id` is not
sent: the service derives it from the manager's assigned home warehouse.

Save both:

- The response's purchase order `id` as `PO_ID`.
- The first response item's `id` as `PO_ITEM_ID`.

The initial status is `OPEN`; the response also includes the line's
`ordered_qty`, `received_qty`, `outstanding_qty`, and the order total.

## 7. Log in as clerk and receive the goods — Auth, then Warehouse

Log in through the **Auth service** at `POST /api/auth/auth/login` with:

```text
username: clerk.test@example.com
password: Clerk-Crate-27!
```

Replace the manager token in **Authorize** with the clerk's token. Submit a
receipt:

```text
POST /api/warehouse/grns
```

```json
{
  "grn_no": "DEMO-GRN-001",
  "po_id": 1,
  "remark": "Local end-to-end demo receipt",
  "items": [
    {
      "po_item_id": 1,
      "qty": 10,
      "bin_id": 1
    }
  ]
}
```

Replace `po_id`, `po_item_id`, and `bin_id` with your actual `PO_ID`,
`PO_ITEM_ID`, and `BIN_ID`. Do not receive more than the purchase-order line's
outstanding quantity.

On success, the response contains the GRN number, PO ID, receiving user ID,
timestamp, and receipt items. Warehouse updates the received quantity, stock
balance, and stock ledger together in one local database transaction. The PO
becomes `CLOSED` if all lines are received; otherwise it becomes `PARTIAL`.

## 8. Verify the stock balance and ledger — Warehouse service

The clerk can read stock in their home warehouse. Replace `1` with
`PRODUCT_ID`:

```text
GET /api/warehouse/stock/balance?product_id=1
```

The response is a page with `items`, `page`, `size`, and `total`. For a product
with a position in the warehouse, its item includes product ID/SKU/name,
warehouse ID/code, quantity, position sequence, and optional expiry date.
After the full receipt above, the quantity should be `10`.

Read the movement history:

```text
GET /api/warehouse/stock/ledger?product_id=1
```

The ledger should contain a `RECEIPT` entry with positive `qty_delta` and a
`balance_after` of `10`.

## 9. Issue some stock as clerk — Warehouse service

With the clerk token still authorized, issue 2 units:

```text
POST /api/warehouse/stock/issue
```

```json
{
  "product_id": 1,
  "quantity": 2,
  "requisition_no": "DEMO-REQ-001"
}
```

Replace `product_id` with `PRODUCT_ID`. Quantity must be positive and no
greater than available stock. The response is a ledger entry; for this
example it has movement type `ISSUE`, `qty_delta` `-2`, and `balance_after`
`8`.

Repeat the two read requests from the previous section. The balance should now
be `8`, and the ledger should show both the receipt and issue entries. The
balance is the current stock snapshot; ledger rows explain how it changed.

## 10. Role summary for this walkthrough

| User | Core actions demonstrated |
|---|---|
| Admin | Create Catalog master data and user accounts |
| Warehouse manager | Create purchase orders |
| Store clerk | Receive goods, issue stock, read purchase orders and stock |

If you try an operation with the wrong role, expect `403 Forbidden`. An
invalid or expired bearer token generally returns `401 Unauthorized`.

## 11. Common responses and troubleshooting

| Status | Typical meaning in this flow |
|---:|---|
| `200` | A read or login request succeeded |
| `201` | A record, purchase order, receipt, or stock movement was created |
| `401` | Login credentials are invalid or the bearer token is not accepted |
| `403` | The current role or warehouse assignment does not allow the action |
| `404` | The referenced record is not found |
| `409` | Duplicate unique value, insufficient stock, or conflicting state |
| `422` | Payload field, ID, quantity, or business validation failed |
| `503` | A required service or database is unavailable |

If Swagger shows `503` while loading `/docs`, confirm all four backend
services are running; the Gateway retrieves each service's OpenAPI document.
If a create request returns `409`, use a new demo name/code/SKU/email/order
number rather than resetting or deleting database data.

## 12. What this first walkthrough intentionally skips

The main journey above creates an order, receives it, issues stock, and
verifies both balance and history. These other operations can be learned and
tested later:

- Manager closes or cancels an order:
  `PATCH /api/warehouse/purchase-orders/{order_id}/close` or
  `PATCH /api/warehouse/purchase-orders/{order_id}/cancel`.
- Manager transfers stock between two warehouses:
  `POST /api/warehouse/stock/transfer`.
- Manager posts a stock count adjustment:
  `POST /api/warehouse/stock/adjust`.
- Manager sets or clears an expiry date:
  `PUT /api/warehouse/stock/expiry/{product_id}`.
- Reports provides read-only reorder, expiry, valuation, and movement views
  under `/api/reports/`.

These are not needed to complete the core demo path.

## 13. Additional Auth service operations

These are called through the Gateway, but the **Auth service** owns the user
records and role decisions.

### List users — admin only

```text
GET /api/auth/users?page=1&size=25
```

No JSON body. `page` starts at 1; `size` can be 1–100. The response is a page
with `items`, `page`, `size`, and `total`. User output includes `id`, email,
name, role, warehouse ID, and active state—not the password or password hash.

### Deactivate a user — admin only

```text
PATCH /api/auth/users/{user_id}/deactivate
```

Replace `{user_id}` with the ID from the user-creation response. This endpoint
has **no request body**. It is a soft deactivation: the account remains stored,
but future logins and token introspection reject it. You cannot deactivate
your own admin account. Do this at the end of testing because a deactivated
manager or clerk cannot use their token again; there is no activate endpoint
in the current API.

## 14. Additional Catalog service operations

All routes in this section are owned by the **Catalog service**. Reads require
an authenticated user; create and update operations require `ADMIN`.
`PUT` requests replace the editable fields as a complete object, so include
all required fields, not just the changed field.

### Read/list existing master data

| Public endpoint | Query/body | What to check |
|---|---|---|
| `GET /api/catalog/categories` | None | Category IDs and names |
| `GET /api/catalog/uoms` | None | Unit IDs, codes, descriptions |
| `GET /api/catalog/suppliers` | None | Supplier IDs and active state |
| `GET /api/catalog/warehouses` | None | Warehouse IDs and active state |
| `GET /api/catalog/warehouses/{warehouse_id}/bins` | Path ID | Bins belonging to that warehouse |
| `GET /api/catalog/products` | Optional `sku`, `name`, `category_id`, `page`, `size` | Paged products; archived products are excluded |
| `GET /api/catalog/products/{product_id}` | Path ID | One non-archived product |

Example filtered product search:

```text
GET /api/catalog/products?sku=DEMO&page=1&size=25
```

### Update a category or unit — admin only

Use the returned row ID in the path. These endpoints require the same complete
body shapes as creation:

```text
PUT /api/catalog/categories/{category_id}
```

```json
{
  "name": "Demo Hardware Updated"
}
```

```text
PUT /api/catalog/uoms/{uom_id}
```

```json
{
  "code": "EA",
  "description": "Each item, updated"
}
```

### Update a supplier — admin only

```text
PUT /api/catalog/suppliers/{supplier_id}
```

```json
{
  "name": "Demo Supply Co",
  "email": "supplier.test@example.com",
  "phone": "+1-555-0101",
  "address": "100 Example Road",
  "payment_terms": "Net 30",
  "is_active": true
}
```

To mark it inactive, set `is_active` to `false`. A manager cannot create a new
purchase order against an inactive supplier.

### Update a warehouse or bin — admin only

`PUT /api/catalog/warehouses/{warehouse_id}` requires the full warehouse
shape:

```json
{
  "code": "DEMO-WH",
  "name": "Demo Warehouse Updated",
  "city": "Test City",
  "is_active": true
}
```

Set `is_active` to `false` to deactivate a warehouse. Do not do that while
testing with users assigned to it.

`PUT /api/catalog/warehouses/{warehouse_id}/bins/{bin_id}` changes a bin code:

```json
{
  "code": "A-02"
}
```

The bin ID must belong to the warehouse in the path.

### Update or archive a product — admin only

`PUT /api/catalog/products/{product_id}` requires the complete product body:

```json
{
  "sku": "DEMO-001",
  "name": "Demo Widget Updated",
  "category_id": 1,
  "uom_id": 1,
  "reorder_level": 5,
  "unit_cost": 8.5
}
```

Replace the example IDs with the actual category and UOM IDs. To archive a
product, use:

```text
DELETE /api/catalog/products/{product_id}
```

There is no JSON body; the success response is `204 No Content`. Archiving is
not a hard delete, but the product is hidden from normal Catalog searches and
cannot be used for new purchase orders (which require active products). Do
not archive the demo product until the rest of the workflow is finished.

## 15. Additional Warehouse service operations

These routes are owned by the **Warehouse service**. Manager/clerk access is
limited to the user's assigned home warehouse. Keep the appropriate role's
token authorized before executing them.

### Read and filter purchase orders

Managers and clerks can read orders in their home warehouse:

```text
GET /api/warehouse/purchase-orders
GET /api/warehouse/purchase-orders?status=OPEN&supplier_id=1&page=1&size=25
GET /api/warehouse/purchase-orders/{order_id}
```

The list filters are optional: `status` (`OPEN`, `PARTIAL`, `CLOSED`, or
`CANCELLED`), `supplier_id`, `page`, and `size` (1–100). The detail route
returns 404 if the order is not in the caller's home warehouse.

### Close or cancel a purchase order — manager only

```text
PATCH /api/warehouse/purchase-orders/{order_id}/close
PATCH /api/warehouse/purchase-orders/{order_id}/cancel
```

Replace the path ID; neither request has a JSON body. Use a separate,
unreceived test order for cancellation so the main receipt walkthrough can
finish. A partially received order cannot be cancelled; close it instead.
Already-final orders cannot transition to a different final state.

### Transfer stock — manager only

Transfers need a second active warehouse in Catalog and stock available at
the manager's home warehouse. The source must equal the manager's assigned
warehouse and the destination must be different.

```text
POST /api/warehouse/stock/transfer
```

```json
{
  "product_id": 1,
  "source_warehouse_id": 1,
  "destination_warehouse_id": 2,
  "quantity": 1
}
```

Replace all IDs with actual values. The response includes a reference ID and
two ledger entries: one `TRANSFER_OUT`, one `TRANSFER_IN`. The service commits
both movements together.

### Adjust a stock count — manager only

`counted_quantity` is the new observed total, not the amount to add. For
example, if the current balance is 8 and the physical count is 9:

```text
POST /api/warehouse/stock/adjust
```

```json
{
  "product_id": 1,
  "counted_quantity": 9,
  "reason": "Demo cycle count correction"
}
```

Replace `product_id` and set `counted_quantity` to the actual count. The
service records the difference as an `ADJUSTMENT` ledger entry. A count equal
to the current balance is rejected with `409` because it would create no
movement.

### Set or clear an expiry date — manager only

An expiry date can be set only when quantity is on hand. `expiry_on` is
required in the body but may be a date or JSON `null`:

```text
PUT /api/warehouse/stock/expiry/{product_id}
```

```json
{
  "expiry_on": "2026-12-10"
}
```

To clear the date:

```json
{
  "expiry_on": null
}
```

The response echoes the expiry value. Setting an expiry for a zero-balance
position returns `409`.

### Query stock positions and movement history

Any signed-in role can query, but manager/clerk are restricted to their home
warehouse. Admin can query across warehouses or provide a warehouse filter.

```text
GET /api/warehouse/stock/balance?product_id=1&warehouse_id=1&page=1&size=25
GET /api/warehouse/stock/ledger?product_id=1&warehouse_id=1&from=2026-11-01&to=2026-11-30&page=1&size=25
```

All query parameters are optional except pagination defaults. On the ledger,
`from` and `to` are inclusive calendar dates; `from` must not be after `to`.
For managers and clerks, do not request another warehouse ID.

## 16. Reports service — read-only tests

Reports is a **read-only composition service**: these requests do not create
or update inventory. It combines Catalog references with Warehouse balances
or movement totals. Reauthorize with the role named below.

### Reorder alert — manager

```text
GET /api/reports/alerts/reorder
```

No body or query parameters. It reports active products in the manager's home
warehouse where `quantity < reorder_level`. To make the demo product appear,
ensure its balance is below its configured reorder level—for example, with
reorder level 5, issue stock until fewer than 5 units remain.

### Expiry alert — manager

First set an expiry date on the demo product using the Warehouse endpoint in
the previous section. Then call:

```text
GET /api/reports/alerts/expiry
```

No body or query parameters. It reports positive stock expiring on or before
today plus the configured `EXPIRY_DAYS` window (30 days by default). A past
expiry date appears with status `EXPIRED`; an upcoming one appears as
`EXPIRING`.

### Inventory valuation — admin

```text
GET /api/reports/reports/valuation
```

No body or query parameters. The result gives one row per Catalog warehouse,
with the current value calculated as each stock quantity multiplied by that
product's Catalog `unit_cost`. This endpoint needs the admin token.

### Movement analysis — admin

```text
GET /api/reports/reports/movement-analysis?from=2026-11-01&to=2026-11-30
```

The required query parameters are `from` and `to` dates in `YYYY-MM-DD`
format; there is no body. Use a range containing the demo issue date. The
response groups issued quantities by product and classifies them as `FAST`,
`MEDIUM`, or `SLOW` using the Reports service's configured thresholds. This
endpoint needs the admin token.

## 17. Complete public endpoint ownership checklist

This index covers the public application endpoints available through the
Gateway. `{id}` values are path parameters; read endpoints generally have no
JSON body. The detailed sections above show the bodies for the core and
additional write operations.

### Auth service

| Public path | Method | Role / input |
|---|---|---|
| `/api/auth/auth/login` | POST | Public; form fields `username`, `password` |
| `/api/auth/auth/me` | GET | Any active authenticated user |
| `/api/auth/users` | GET | Admin; optional `page`, `size` |
| `/api/auth/users` | POST | Admin; `UserCreate` JSON (manager/clerk require active `warehouse_id`) |
| `/api/auth/users/{user_id}/deactivate` | PATCH | Admin; no body; cannot deactivate self |

### Catalog service

| Public path | Method | Role / input |
|---|---|---|
| `/api/catalog/categories` | GET | Authenticated |
| `/api/catalog/categories` | POST | Admin; category JSON |
| `/api/catalog/categories/{category_id}` | PUT | Admin; category JSON |
| `/api/catalog/uoms` | GET | Authenticated |
| `/api/catalog/uoms` | POST | Admin; UOM JSON |
| `/api/catalog/uoms/{uom_id}` | PUT | Admin; UOM JSON |
| `/api/catalog/suppliers` | GET | Authenticated |
| `/api/catalog/suppliers` | POST | Admin; supplier JSON |
| `/api/catalog/suppliers/{supplier_id}` | PUT | Admin; supplier JSON |
| `/api/catalog/warehouses` | GET | Authenticated |
| `/api/catalog/warehouses` | POST | Admin; warehouse JSON |
| `/api/catalog/warehouses/{warehouse_id}` | PUT | Admin; warehouse JSON |
| `/api/catalog/warehouses/{warehouse_id}/bins` | GET | Admin or user assigned to this warehouse |
| `/api/catalog/warehouses/{warehouse_id}/bins` | POST | Admin; bin JSON |
| `/api/catalog/warehouses/{warehouse_id}/bins/{bin_id}` | PUT | Admin; bin JSON |
| `/api/catalog/products` | GET | Authenticated; optional SKU/name/category/page/size filters |
| `/api/catalog/products` | POST | Admin; product JSON |
| `/api/catalog/products/{product_id}` | GET | Authenticated |
| `/api/catalog/products/{product_id}` | PUT | Admin; product JSON |
| `/api/catalog/products/{product_id}` | DELETE | Admin; no body; soft archive, `204` response |

### Warehouse service

| Public path | Method | Role / input |
|---|---|---|
| `/api/warehouse/purchase-orders` | POST | Manager; purchase-order JSON |
| `/api/warehouse/purchase-orders` | GET | Manager or clerk; optional status/supplier/page/size |
| `/api/warehouse/purchase-orders/{order_id}` | GET | Manager or clerk in the order's home warehouse |
| `/api/warehouse/purchase-orders/{order_id}/close` | PATCH | Manager; no body |
| `/api/warehouse/purchase-orders/{order_id}/cancel` | PATCH | Manager; no body |
| `/api/warehouse/grns` | POST | Clerk; GRN JSON |
| `/api/warehouse/stock/issue` | POST | Clerk; issue JSON |
| `/api/warehouse/stock/transfer` | POST | Manager; transfer JSON |
| `/api/warehouse/stock/adjust` | POST | Manager; adjustment JSON |
| `/api/warehouse/stock/expiry/{product_id}` | PUT | Manager; expiry JSON |
| `/api/warehouse/stock/balance` | GET | Authenticated; optional product/warehouse/page/size |
| `/api/warehouse/stock/ledger` | GET | Authenticated; optional product/warehouse/from/to/page/size |

### Reports service

| Public path | Method | Role / input |
|---|---|---|
| `/api/reports/alerts/reorder` | GET | Manager; no parameters |
| `/api/reports/alerts/expiry` | GET | Manager; no parameters |
| `/api/reports/reports/valuation` | GET | Admin; no parameters |
| `/api/reports/reports/movement-analysis` | GET | Admin; required `from` and `to` date query parameters |

The repeated `reports` segment in the last two public paths is intentional:
the Gateway adds `/api/reports` to the Reports service-local paths
`/reports/valuation` and `/reports/movement-analysis`.

### Internal service-to-service endpoints (not Swagger operations)

These are implementation endpoints called by other services. They are
excluded from the public OpenAPI document and require the shared
`X-Service-Token`; they are not part of the manual Swagger walkthrough. Never
paste the real service token into this document or public API examples.

| Owning service | Service-local endpoint | Used for |
|---|---|---|
| Auth | `POST /internal/introspect` | Other services validate bearer tokens and active accounts |
| Catalog | `GET /internal/products` | Warehouse/Reports validate or enrich product references |
| Catalog | `GET /internal/suppliers/{supplier_id}` | Warehouse validates supplier references |
| Catalog | `GET /internal/warehouses` | Warehouse/Reports look up warehouse references |
| Catalog | `GET /internal/warehouses/{warehouse_id}` | Services validate warehouse references |
| Catalog | `GET /internal/bins/{bin_id}` | Services look up a bin |
| Catalog | `GET /internal/bins` | Warehouse validates bins against a warehouse |
| Warehouse | `GET /stock/internal/balances` | Reports reads balance snapshots |
| Warehouse | `GET /stock/internal/issue-totals` | Reports reads aggregated issue quantities |

## Source references

- Gateway path forwarding and combined Swagger: [api-gateway/main.py](../api-gateway/main.py)
- Login and user management: [Auth routes](../auth-service/app/routers/auth.py),
  [user routes](../auth-service/app/routers/users.py), and
  [Auth schemas](../auth-service/app/schemas.py)
- Catalog create routes: [master data](../catalog-service/app/routers/master_data.py),
  [facilities](../catalog-service/app/routers/facilities.py), and
  [products](../catalog-service/app/routers/products.py)
- Warehouse flow: [inbound routes](../warehouse-service/app/routers/inbound.py),
  [inventory routes](../warehouse-service/app/routers/inventory.py),
  [purchase-order service](../warehouse-service/app/services/purchase_orders.py),
  and [receipt service](../warehouse-service/app/services/receiving.py)
