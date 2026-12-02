# Presentation Payload Sheet

## Handoff Context

This sheet carries the quick-paste context from the repository fact-pack task and the presentation-payload task. It is grounded in the active source, not the historical/proposal docs: five FastAPI processes, three PostgreSQL-owning services, and the Reports and Gateway processes that do not own databases. Use actual IDs returned by the service; every body below follows the Pydantic and database constraints in the current code. This document is self-contained for a coding agent or presenter that needs the demo sequence, payloads, and role switches.

## Exact Demo Sequence

Use these demo values:

- Warehouse ID: returned `WAREHOUSE_ID`
- Bin ID: returned `BIN_ID`
- Category ID: returned `CATEGORY_ID`
- UOM ID: returned `UOM_ID`
- Supplier ID: returned `SUPPLIER_ID`
- Product ID: returned `PRODUCT_ID`
- PO ID: returned `PO_ID`
- PO item ID: returned `PO_ITEM_ID`

The product uses `reorder_level: 12`, so full receipt of 10 plus issue of 2 leaves 8 and correctly triggers reorder.

| # | Gateway path | Token role | Full body / form | Expected | Point at | Say aloud |
|---|---|---|---|---|---|---|
| 1 | `POST /api/catalog/categories` | ADMIN | `{"name":"Demo Hardware"}` | 201 | `id`, `name` | The admin creates a category first; category and UOM IDs are master-data dependencies for the product. |
| 2 | `POST /api/catalog/uoms` | ADMIN | `{"code":"EA","description":"Each item"}` | 201 | `id`, `code` | This unit of measure will describe the demo product and is not a quantity limit. |
| 3 | `POST /api/catalog/suppliers` | ADMIN | `{"name":"Demo Supply Co","email":"supplier.test@example.com","phone":"+1-555-0101","address":"100 Example Road","payment_terms":"Net 30","is_active":true}` | 201 | `id`, `name`, `is_active` | The supplier becomes an active reference for the later purchase order. |
| 4 | `POST /api/catalog/warehouses` | ADMIN | `{"code":"DEMO-WH","name":"Demo Warehouse","city":"Test City","is_active":true}` | 201 | `id`, `code`, `is_active` | This warehouse is the manager and clerk home warehouse and also a source of stock scope. |
| 5 | `POST /api/catalog/warehouses/{WAREHOUSE_ID}/bins` | ADMIN | `{"code":"A-01"}` | 201 | `id`, `warehouse_id`, `code` | The bin belongs to this warehouse, although the stock balance itself is tracked by product and warehouse. |
| 6 | `POST /api/catalog/products` | ADMIN | `{"sku":"DEMO-001","name":"Demo Widget","category_id":{CATEGORY_ID},"uom_id":{UOM_ID},"reorder_level":12,"unit_cost":8.50}` | 201 | `id`, `sku`, `reorder_level`, `is_deleted` | The product has a reorder level of 12, positive stock 8 will be below the threshold after issue. |
| 7 | `POST /api/auth/users` | ADMIN | `{"email":"manager.test@example.com","password":"Manager-Crate-27!","full_name":"Demo Warehouse Manager","role":"WAREHOUSE_MANAGER","warehouse_id":{WAREHOUSE_ID}}` | 201 | `id`, `role`, `warehouse_id`, `is_active` | Auth creates the manager with a real warehouse assignment that later becomes the source of scope. |
| 8 | `POST /api/auth/users` | ADMIN | `{"email":"clerk.test@example.com","password":"Clerk-Crate-27!","full_name":"Demo Store Clerk","role":"STORE_CLERK","warehouse_id":{WAREHOUSE_ID}}` | 201 | `id`, `role`, `warehouse_id`, `is_active` | Auth creates the store clerk for the same warehouse; the password is hashed and never returned. |
| 9 | `POST /api/auth/auth/login` | Public | Form: `username=manager.test@example.com`, `password=Manager-Crate-27!` | 200 | `access_token`, `token_type` | The login is OAuth2 form data, not JSON, and returns a bearer token that Swagger stores. |
| 10 | `POST /api/warehouse/purchase-orders` | WAREHOUSE_MANAGER | `{"po_no":"DEMO-PO-001","supplier_id":{SUPPLIER_ID},"ordered_on":"2026-11-29","items":[{"product_id":{PRODUCT_ID},"ordered_qty":10,"unit_price":8.50}]}` | 201 | `id`, `status` (`OPEN`), `total_amount`, first item `id` | The warehouse is not supplied in the body; the manager's home warehouse is resolved from the active user record. |
| 11 | `POST /api/auth/auth/login` | Public | Form: `username=clerk.test@example.com`, `password=Clerk-Crate-27!` | 200 | `access_token`, `token_type` | I now switch to the clerk token because receiving goods is a clerk operation. |
| 12 | `POST /api/warehouse/grns` | STORE_CLERK | `{"grn_no":"DEMO-GRN-001","po_id":{PO_ID},"remark":"Local end-to-end demo receipt","items":[{"po_item_id":{PO_ITEM_ID},"qty":10,"bin_id":{BIN_ID}}]}` | 201 | `id`, `po_id`, `items[0].qty`, `items[0].bin_id` | The full receipt updates PO received quantity, balance, and ledger together; save the first GRN item to prove the receipt. |
| 13 | `GET /api/warehouse/stock/balance?product_id={PRODUCT_ID}&warehouse_id={WAREHOUSE_ID}&page=1&size=25` | STORE_CLERK or WAREHOUSE_MANAGER | No body | 200 | `items[0].quantity` = `10` | The balance read should show ten units after the full receipt and remain scoped to the clerk or manager home warehouse. |
| 14 | `GET /api/warehouse/stock/ledger?product_id={PRODUCT_ID}&warehouse_id={WAREHOUSE_ID}&from=2026-11-29&to=2026-11-29&page=1&size=25` | STORE_CLERK or WAREHOUSE_MANAGER | No body | 200 | first `movement_type` = `RECEIPT`, `qty_delta`, `balance_after` | The ledger append shows the receipt movement that changed the balance. |
| 15 | `POST /api/warehouse/stock/issue` | STORE_CLERK | `{"product_id":{PRODUCT_ID},"quantity":2,"requisition_no":"DEMO-REQ-001"}` | 201 | `movement_type` = `ISSUE`, `qty_delta` = negative, `balance_after` = `8` | I issue two units, reducing the balance from ten to eight and incrementing the stock position sequence. |
| 16 | `POST /api/warehouse/stock/issue` | STORE_CLERK | `{"product_id":{PRODUCT_ID},"quantity":99,"requisition_no":"DEMO-FAIL-99"}` | 409 | `detail` | The 99-unit issue is deliberately larger than available stock and must fail without changing the balance or ledger. |
| 17 | `POST /api/warehouse/stock/adjust` | WAREHOUSE_MANAGER | `{"product_id":{PRODUCT_ID},"counted_quantity":8,"reason":""}` | 422 | `detail[0].loc`, `detail[0].msg` | This intentionally empty reason fails Pydantic validation before the adjustment handler because reason requires at least one character. |
| 18 | `POST /api/warehouse/stock/adjust` | STORE_CLERK | `{"product_id":{PRODUCT_ID},"counted_quantity":8,"reason":"Wrong-role demo"}` | 403 | `detail` | The clerk token cannot call the manager-only adjustment endpoint, demonstrating authorization at the service dependency. |
| 19 | `GET /api/reports/alerts/reorder` | WAREHOUSE_MANAGER | No body | 200 | row for `{PRODUCT_ID}` with `quantity` = `8`, `reorder_level` = `12` | The reorder report uses a strict less-than comparison, so quantity eight against twelve appears in the alert. |
| 20 | `POST /api/auth/auth/login` | Public | Form: `username=admin.test@example.com`, `password=<your bootstrapped admin password>` | 200 | `access_token`, `token_type` | I switch back to the administrator token for the valuation and movement reports. |
| 21 | `GET /api/reports/reports/valuation` | ADMIN | No body | 200 | warehouse row `warehouse_id`, `warehouse_code`, `value` | Valuation multiplies current warehouse/product quantity by each product's unit cost and groups the result by warehouse. |
| 22 | `GET /api/reports/reports/movement-analysis?from=2026-11-29&to=2026-11-29` | ADMIN | No body | 200 | `{PRODUCT_ID}` row `issued_quantity` = `2`, `classification` = `SLOW` | Movement analysis reads issue totals for the date range and classifies the two issued units using the Reports thresholds; two is at or below the default slow threshold of five. |

## Response-Key Summary

- Login: `{"access_token":"<jwt>","token_type":"bearer"}`
- Create user: `id`, `email`, `full_name`, `role`, `warehouse_id`, `is_active`
- Create product: `id`, `sku`, `name`, `category_id`, `uom_id`, `reorder_level`, `unit_cost`, `is_deleted`
- Create PO: `id`, `po_no`, `supplier_id`, `warehouse_id`, `status`, `ordered_on`, `total_amount`, `items[]`
- GRN: `id`, `grn_no`, `po_id`, `received_by`, `received_on`, `remark`, `items[]`
- Balance page: `items[]`, `page`, `size`, `total`
- Ledger page: `items[]`, `page`, `size`, `total`
- Issue/adjust ledger: `id`, `product_id`, `warehouse_id`, `movement_type`, `qty_delta`, `reference_type`, `reference_id`, `balance_after`, `position_seq`, `reason`, `created_by`, `created_at`
- Reorder: array rows containing `product_id`, `sku`, `name`, `quantity`, `reorder_level`
- Valuation: array rows containing `warehouse_id`, `warehouse_code`, `warehouse_name`, `value`
- Movement: array rows containing `product_id`, `sku`, `name`, `issued_quantity`, `classification`

## Troubleshooting

- **409 repeated names:** category, UOM, warehouse, bin, supplier, SKU, PO number, GRN number, and email have uniqueness constraints or duplicate business checks. Use unique demo suffixes and fresh IDs, then continue in order.
- **503 on combined `/docs`:** `/openapi.json` fetches all four backend OpenAPI documents. Auth, Catalog, Warehouse, and Reports must all be reachable. Gateway `/health` and its UI shell can work while a backend is unavailable, but the combined page or proxied OpenAPI cannot succeed until all four respond.
- **Empty adjustment reason:** send a real non-empty string; `reason` rejects `""` with 422.
- **Balance not eight:** verify the full GRN quantity was ten and the issue quantity was two, and use the clerk or manager home warehouse ID in the read query.

