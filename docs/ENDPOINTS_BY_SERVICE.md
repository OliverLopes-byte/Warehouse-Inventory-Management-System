# Endpoints by service

This is a route inventory of the active FastAPI microservices. Paths in the
**Service path** column are relative to that service. The **Gateway path**
column shows the corresponding route through the API Gateway, when applicable.
`{...}` denotes a path parameter.

The gateway maps service paths as follows:

| Service | Gateway prefix |
| --- | --- |
| Auth | `/api/auth` |
| Catalog | `/api/catalog` |
| Warehouse | `/api/warehouse` |
| Reports | `/api/reports` |

For example, Auth's `POST /auth/login` is available through the gateway at
`POST /api/auth/auth/login`.

## API Gateway

| Method | Path | Purpose | Who can use it |
| --- | --- | --- | --- |
| `GET` | `/` | Redirects to the shared Swagger UI | Public |
| `GET` | `/docs` | Shared Swagger UI | Public |
| `GET` | `/health` | Gateway process health | Public |
| `GET` | `/openapi.json` | Combined OpenAPI document for the services | Public |
| `GET` | `/static/{path}` | Serves Swagger UI static assets | Public |
| `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`, `HEAD` | `/api/{auth\|catalog\|warehouse\|reports}/{path}` | Proxies a request to the corresponding service | Same access rules as the destination route |

## Auth service

| Method | Service path | Gateway path | Purpose | Who can use it |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | `/api/auth/health` | Service and database health | Public |
| `POST` | `/auth/login` | `/api/auth/auth/login` | Log in and receive an access token | Public |
| `GET` | `/auth/me` | `/api/auth/auth/me` | Get the current user's identity | Any authenticated active user |
| `GET` | `/users` | `/api/auth/users` | List users | ADMIN |
| `POST` | `/users` | `/api/auth/users` | Create a user | ADMIN |
| `PATCH` | `/users/{user_id}/deactivate` | `/api/auth/users/{user_id}/deactivate` | Deactivate a user | ADMIN |
| `POST` | `/internal/introspect` | `/api/auth/internal/introspect`* | Validate and inspect a token for another service | Trusted service (`X-Service-Token`) with a bearer token to inspect |

## Catalog service

| Method | Service path | Gateway path | Purpose | Who can use it |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | `/api/catalog/health` | Service and database health | Public |
| `GET` | `/categories` | `/api/catalog/categories` | List categories | Any authenticated active user |
| `POST` | `/categories` | `/api/catalog/categories` | Create a category | ADMIN |
| `PUT` | `/categories/{category_id}` | `/api/catalog/categories/{category_id}` | Update a category | ADMIN |
| `GET` | `/uoms` | `/api/catalog/uoms` | List units of measure | Any authenticated active user |
| `POST` | `/uoms` | `/api/catalog/uoms` | Create a unit of measure | ADMIN |
| `PUT` | `/uoms/{uom_id}` | `/api/catalog/uoms/{uom_id}` | Update a unit of measure | ADMIN |
| `GET` | `/suppliers` | `/api/catalog/suppliers` | List suppliers | Any authenticated active user |
| `POST` | `/suppliers` | `/api/catalog/suppliers` | Create a supplier | ADMIN |
| `PUT` | `/suppliers/{supplier_id}` | `/api/catalog/suppliers/{supplier_id}` | Update a supplier | ADMIN |
| `GET` | `/products` | `/api/catalog/products` | Search and list products | Any authenticated active user |
| `GET` | `/products/{product_id}` | `/api/catalog/products/{product_id}` | Get a product | Any authenticated active user |
| `POST` | `/products` | `/api/catalog/products` | Create a product | ADMIN |
| `PUT` | `/products/{product_id}` | `/api/catalog/products/{product_id}` | Update a product | ADMIN |
| `DELETE` | `/products/{product_id}` | `/api/catalog/products/{product_id}` | Archive a product | ADMIN |
| `GET` | `/warehouses` | `/api/catalog/warehouses` | List warehouses | Any authenticated active user |
| `POST` | `/warehouses` | `/api/catalog/warehouses` | Create a warehouse | ADMIN |
| `PUT` | `/warehouses/{warehouse_id}` | `/api/catalog/warehouses/{warehouse_id}` | Update a warehouse | ADMIN |
| `GET` | `/warehouses/{warehouse_id}/bins` | `/api/catalog/warehouses/{warehouse_id}/bins` | List bins in a warehouse | Authenticated active user; non-admins are limited to their home warehouse |
| `POST` | `/warehouses/{warehouse_id}/bins` | `/api/catalog/warehouses/{warehouse_id}/bins` | Create a bin | ADMIN |
| `PUT` | `/warehouses/{warehouse_id}/bins/{bin_id}` | `/api/catalog/warehouses/{warehouse_id}/bins/{bin_id}` | Update a bin | ADMIN |
| `GET` | `/internal/products` | `/api/catalog/internal/products`* | Product lookup for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/internal/suppliers/{supplier_id}` | `/api/catalog/internal/suppliers/{supplier_id}`* | Supplier lookup for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/internal/warehouses` | `/api/catalog/internal/warehouses`* | Warehouse lookup for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/internal/warehouses/{warehouse_id}` | `/api/catalog/internal/warehouses/{warehouse_id}`* | Single warehouse lookup for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/internal/bins/{bin_id}` | `/api/catalog/internal/bins/{bin_id}`* | Bin lookup for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/internal/bins` | `/api/catalog/internal/bins`* | Bin lookup by warehouse and IDs | Trusted service (`X-Service-Token`) |

## Warehouse service

| Method | Service path | Gateway path | Purpose | Who can use it |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | `/api/warehouse/health` | Service and database health | Public |
| `POST` | `/purchase-orders` | `/api/warehouse/purchase-orders` | Create a purchase order | WAREHOUSE_MANAGER |
| `GET` | `/purchase-orders` | `/api/warehouse/purchase-orders` | List purchase orders | WAREHOUSE_MANAGER or STORE_CLERK; own home warehouse |
| `GET` | `/purchase-orders/{order_id}` | `/api/warehouse/purchase-orders/{order_id}` | Get a purchase order | WAREHOUSE_MANAGER or STORE_CLERK; own home warehouse |
| `PATCH` | `/purchase-orders/{order_id}/close` | `/api/warehouse/purchase-orders/{order_id}/close` | Close a purchase order | WAREHOUSE_MANAGER |
| `PATCH` | `/purchase-orders/{order_id}/cancel` | `/api/warehouse/purchase-orders/{order_id}/cancel` | Cancel a purchase order | WAREHOUSE_MANAGER |
| `POST` | `/grns` | `/api/warehouse/grns` | Record a goods receipt note | STORE_CLERK |
| `POST` | `/stock/issue` | `/api/warehouse/stock/issue` | Issue stock | STORE_CLERK |
| `POST` | `/stock/transfer` | `/api/warehouse/stock/transfer` | Transfer stock between warehouses | WAREHOUSE_MANAGER |
| `POST` | `/stock/adjust` | `/api/warehouse/stock/adjust` | Adjust stock after a count | WAREHOUSE_MANAGER |
| `PUT` | `/stock/expiry/{product_id}` | `/api/warehouse/stock/expiry/{product_id}` | Set or clear a product's stock expiry date | WAREHOUSE_MANAGER |
| `GET` | `/stock/balance` | `/api/warehouse/stock/balance` | View stock balances | Any authenticated active user; warehouse scope enforced |
| `GET` | `/stock/ledger` | `/api/warehouse/stock/ledger` | View stock movement history | Any authenticated active user; warehouse scope enforced |
| `GET` | `/stock/internal/balances` | `/api/warehouse/stock/internal/balances`* | Stock-balance data for other services | Trusted service (`X-Service-Token`) |
| `GET` | `/stock/internal/issue-totals` | `/api/warehouse/stock/internal/issue-totals`* | Stock issue totals for other services | Trusted service (`X-Service-Token`) |

## Reports service

| Method | Service path | Gateway path | Purpose | Who can use it |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | `/api/reports/health` | Reports process health | Public |
| `GET` | `/alerts/reorder` | `/api/reports/alerts/reorder` | Reorder alerts | WAREHOUSE_MANAGER |
| `GET` | `/alerts/expiry` | `/api/reports/alerts/expiry` | Expiry alerts | WAREHOUSE_MANAGER |
| `GET` | `/reports/valuation` | `/api/reports/reports/valuation` | Inventory valuation | ADMIN |
| `GET` | `/reports/movement-analysis` | `/api/reports/reports/movement-analysis` | Stock movement analysis | ADMIN |

## Notes

- Rows marked `*` are internal service-to-service routes. They are excluded
  from the shared Swagger specification and require the shared service token.
  The gateway does not forward the service-token header, so call these through
  their owning service directly from trusted services rather than through the
  gateway.
- Query parameters are omitted from the table; for example, list and search
  routes accept pagination or filtering parameters as defined by their
  handlers.
- Each service also exposes FastAPI's generated `GET /docs`,
  `GET /docs/oauth2-redirect`, `GET /redoc`, and `GET /openapi.json` when
  accessed directly; these documentation routes are public. The gateway
  provides the shared `/docs` and `/openapi.json`; it rejects attempts to
  access a service's docs through the `/api/{service}` proxy path.
- Paths and methods are based on the active service route declarations. The
  gateway path is formed by adding the service prefix to the service path.
