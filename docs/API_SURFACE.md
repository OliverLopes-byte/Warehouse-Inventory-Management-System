# Public API surface

The API Gateway at `http://localhost:8000` publishes one combined Swagger
document at `/docs`. Its public OpenAPI contract contains **exactly 32
operations**. The Gateway prefixes each service-local path with its public
service prefix; the paths below are the complete URLs shown in Swagger.

All operations except Gateway `GET /health` and Auth `POST /api/auth/auth/login`
require a valid bearer token for an active account. Role and warehouse-scope
checks remain in the owning service.

## Public operations

| # | Gateway operation | Owner | Access | Workflow |
|---:|---|---|---|---|
| 1 | `POST /api/auth/auth/login` | Auth | Login credentials; no bearer token | Sign in and obtain a JWT |
| 2 | `POST /api/auth/users` | Auth | Administrator | Create an account |
| 3 | `PATCH /api/auth/users/{user_id}/deactivate` | Auth | Administrator | Deactivate an account |
| 4 | `GET /api/catalog/categories` | Catalog | Any authenticated role | Read categories |
| 5 | `POST /api/catalog/categories` | Catalog | Administrator | Create a category |
| 6 | `PUT /api/catalog/categories/{category_id}` | Catalog | Administrator | Update a category |
| 7 | `GET /api/catalog/uoms` | Catalog | Any authenticated role | Read units of measure |
| 8 | `POST /api/catalog/uoms` | Catalog | Administrator | Create a unit of measure |
| 9 | `PUT /api/catalog/uoms/{uom_id}` | Catalog | Administrator | Update a unit of measure |
| 10 | `GET /api/catalog/products` | Catalog | Any authenticated role | Search products |
| 11 | `POST /api/catalog/products` | Catalog | Administrator | Create a product |
| 12 | `PUT /api/catalog/products/{product_id}` | Catalog | Administrator | Update a product |
| 13 | `DELETE /api/catalog/products/{product_id}` | Catalog | Administrator | Archive a product |
| 14 | `POST /api/catalog/suppliers` | Catalog | Administrator | Create a supplier |
| 15 | `POST /api/catalog/warehouses` | Catalog | Administrator | Create a warehouse |
| 16 | `POST /api/catalog/warehouses/{warehouse_id}/bins` | Catalog | Administrator | Create a bin |
| 17 | `POST /api/warehouse/purchase-orders` | Warehouse | Warehouse manager | Create a purchase order |
| 18 | `GET /api/warehouse/purchase-orders` | Warehouse | Manager or store clerk; home-warehouse scoped | List purchase orders |
| 19 | `PATCH /api/warehouse/purchase-orders/{order_id}/close` | Warehouse | Warehouse manager | Close an eligible purchase order |
| 20 | `PATCH /api/warehouse/purchase-orders/{order_id}/cancel` | Warehouse | Warehouse manager | Cancel an eligible purchase order |
| 21 | `POST /api/warehouse/grns` | Warehouse | Store clerk | Receive goods against an order |
| 22 | `POST /api/warehouse/stock/issue` | Warehouse | Store clerk | Issue stock |
| 23 | `POST /api/warehouse/stock/transfer` | Warehouse | Warehouse manager | Transfer stock between warehouses |
| 24 | `POST /api/warehouse/stock/adjust` | Warehouse | Warehouse manager | Record a stock adjustment |
| 25 | `PUT /api/warehouse/stock/expiry/{product_id}` | Warehouse | Warehouse manager | Set or clear stock expiry |
| 26 | `GET /api/warehouse/stock/balance` | Warehouse | Any authenticated role; managers and clerks are home-warehouse scoped | Read stock balances |
| 27 | `GET /api/warehouse/stock/ledger` | Warehouse | Any authenticated role; managers and clerks are home-warehouse scoped | Read stock movement history |
| 28 | `GET /api/reports/alerts/reorder` | Reports | Warehouse manager | Review reorder alerts |
| 29 | `GET /api/reports/alerts/expiry` | Reports | Warehouse manager | Review expiry alerts |
| 30 | `GET /api/reports/reports/valuation` | Reports | Administrator | Review stock valuation |
| 31 | `GET /api/reports/reports/movement-analysis` | Reports | Administrator | Review movement analysis |
| 32 | `GET /health` | API Gateway | Public | Check Gateway process status |

## Story coverage

The approved surface retains the 22 indicative operations from the supplied
API list and adds 10 operations required to demonstrate the stated workflows:

- Category and UOM reads, creates, and updates (6) support master-data
  maintenance.
- User deactivation (1) supports the account-deactivation story.
- Purchase-order cancellation (1) supports the close-or-cancel workflow.
- Setting stock expiry and reading expiry alerts (2) support expiry warnings.

Together, the 32 operations cover authentication and account administration,
catalog setup, product lifecycle, purchase-order creation/listing/closure or
cancellation, goods receipt, stock issue/transfer/adjustment, expiry and
reorder alerts, balance and ledger review, and valuation/movement reporting.
Receiving continues to update the purchase order, stock balance, and ledger
within Warehouse's local transaction.

## Routes intentionally not public

These routes were removed from the service routers, not merely hidden from
Swagger:

- Auth: `GET /auth/me` and `GET /users`.
- Catalog: `GET /products/{product_id}`; supplier list/update; warehouse
  list/update; and bin list/update.
- Warehouse: `GET /purchase-orders/{order_id}`. Use the retained purchase
  order list with filters to inspect order state.

Supplier, warehouse, and bin creation remain available; their other public
CRUD operations are intentionally excluded. Product listing, update, and
archive remain available.

## Internal and operational routes

Internal service-to-service routes are still registered and protected, but are
excluded from public OpenAPI. Keep them: Auth introspection is used to validate
active accounts; Catalog lookups validate remote references; Warehouse
internal balance and issue-total reads support Reports.

| Service-local internal route | Used by |
|---|---|
| Auth `POST /internal/introspect` | Catalog, Warehouse, Reports |
| Catalog `GET /internal/products` | Warehouse, Reports |
| Catalog `GET /internal/suppliers/{supplier_id}` | Warehouse |
| Catalog `GET /internal/warehouses` | Warehouse, Reports |
| Catalog `GET /internal/warehouses/{warehouse_id}` | Auth, Warehouse, Reports |
| Catalog `GET /internal/bins/{bin_id}` | Warehouse |
| Catalog `GET /internal/bins` | Warehouse |
| Warehouse `GET /stock/internal/balances` | Reports |
| Warehouse `GET /stock/internal/issue-totals` | Reports |

Each backend service still has a process health handler on its own port. Those
handlers remain callable but are excluded from the Gateway document; only the
Gateway's `GET /health` is counted in the 32 public operations.

The Gateway keeps the `/api/auth`, `/api/catalog`, `/api/warehouse`, and
`/api/reports` prefixes. A removed method on a path that still supports other
methods may return `405 Method Not Allowed`; a removed path returns the
service's normal `404 Not Found`. Neither response indicates that the retained
operation on that path was removed.
