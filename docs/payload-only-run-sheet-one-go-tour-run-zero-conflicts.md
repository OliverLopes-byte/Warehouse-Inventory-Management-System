# Payload-Only Run Sheet: One-Go "Tour" Run

One continuous run, every value brand new. The "Tour" namespace (TOUR-..., tour@, Toy Tour) has never been used, so nothing collides with the earlier toy/EA/V2 records. Do the steps top to bottom in one session, pasting each saved ID into the next body. If any create still returns 409, change only that one value (e.g. TOUR-PO-002) and continue.

---

## LOGIN 1: ADMIN

`POST /api/auth/auth/login` (form fields, not JSON)

| username | password |
|---|---|
| admin.test@example.com | Crate-River-27! |

Copy `access_token` → **Authorize** → paste → Authorize → Close.

---

## ADMIN: master data (one-go chain)

**A1 Category:** `POST /api/catalog/categories`
```json
{"name": "Toy Tour"}
```
Save → `CATEGORY_ID`

**A2 UOM:** `POST /api/catalog/uoms`
```json
{"code": "PCS", "description": "Individual pieces"}
```
Save → `UOM_ID`

**A3 Supplier:** `POST /api/catalog/suppliers`
```json
{"name": "Toy Tour Trading", "email": "toytour@example.com", "phone": "+1-555-0103", "address": "300 Example Road", "payment_terms": "Net 30", "is_active": true}
```
Save → `SUPPLIER_ID`

**A4 Warehouse:** `POST /api/catalog/warehouses`
```json
{"code": "TOUR-WH", "name": "Toy Tour Warehouse", "city": "Tour City", "is_active": true}
```
Save → `WAREHOUSE_ID`

**A5 Bin:** `POST /api/catalog/warehouses/{WAREHOUSE_ID}/bins`
```json
{"code": "C-03"}
```
Save → `BIN_ID`

**A6 Product:** `POST /api/catalog/products`
```json
{"sku": "TOUR-001", "name": "Demo Tour Bus", "category_id": 1, "uom_id": 1, "reorder_level": 12, "unit_cost": 5.75}
```
Use YOUR `CATEGORY_ID` and `UOM_ID`. Save → `PRODUCT_ID`

**Verify:** `GET /api/catalog/products?sku=TOUR-001&page=1&size=25`

---

## ADMIN: create users

**B1 Manager:** `POST /api/auth/users`
```json
{"email": "manager.tour@example.com", "password": "Manager-Tour-27!", "full_name": "Toy Tour Manager", "role": "WAREHOUSE_MANAGER", "warehouse_id": 1}
```
Use YOUR `WAREHOUSE_ID`.

**B2 Clerk:** `POST /api/auth/users`
```json
{"email": "clerk.tour@example.com", "password": "Clerk-Tour-27!", "full_name": "Toy Tour Clerk", "role": "STORE_CLERK", "warehouse_id": 1}
```
Use YOUR `WAREHOUSE_ID`.

**Verify:** `GET /api/auth/users?page=1&size=25`

---

## LOGIN 2: MANAGER

| username | password |
|---|---|
| manager.tour@example.com | Manager-Tour-27! |

Copy `access_token` → **Authorize** → replace.

**C1 Purchase order:** `POST /api/warehouse/purchase-orders`
```json
{"po_no": "TOUR-PO-001", "supplier_id": 1, "ordered_on": "2026-11-29", "items": [{"product_id": 1, "ordered_qty": 10, "unit_price": 5.75}]}
```
Use YOUR `SUPPLIER_ID` and `PRODUCT_ID`. Save → `PO_ID` and first item's `id` = `PO_ITEM_ID`. Status = `OPEN`, total = 57.50.

**Verify:** `GET /api/warehouse/purchase-orders?status=OPEN`

---

## LOGIN 3: CLERK

| username | password |
|---|---|
| clerk.tour@example.com | Clerk-Tour-27! |

Copy `access_token` → **Authorize** → replace.

**D1 Full receipt:** `POST /api/warehouse/grns`
```json
{"grn_no": "TOUR-GRN-001", "po_id": 1, "remark": "Toy Tour demo receipt", "items": [{"po_item_id": 1, "qty": 10, "bin_id": 1}]}
```
Use YOUR `PO_ID`, `PO_ITEM_ID`, `BIN_ID`. PO becomes `CLOSED`.

**Verify:** `GET /api/warehouse/stock/balance?product_id=1` → quantity 10
**Verify:** `GET /api/warehouse/stock/ledger?product_id=1` → RECEIPT row, balance_after 10

**D2 Issue:** `POST /api/warehouse/stock/issue`
```json
{"product_id": 1, "quantity": 2, "requisition_no": "TOUR-REQ-001"}
```
Response: `ISSUE`, `qty_delta -2`, `balance_after 8`.

**Verify:** `GET /api/warehouse/stock/balance?product_id=1` → quantity 8

---

## CLERK: failure demos (same token)

**E1 → 409:** `POST /api/warehouse/stock/issue`
```json
{"product_id": 1, "quantity": 99, "requisition_no": "TOUR-FAIL-99"}
```

**E2 → 403:** `POST /api/warehouse/stock/adjust`
```json
{"product_id": 1, "counted_quantity": 8, "reason": "Wrong role demo"}
```

**E3 → 403:** `GET /api/reports/alerts/reorder` (no body)

**E4 → 422:** `POST /api/warehouse/stock/issue`
```json
{"product_id": 1, "quantity": 0, "requisition_no": "TOUR-ZERO"}
```

---

## LOGIN 4: MANAGER (again)

Same credentials as LOGIN 2 → **Authorize** → replace.

**F1 Reorder alert:** `GET /api/reports/alerts/reorder` (no body)
→ row for TOUR-001: quantity 8, reorder_level 12

**F2 Adjust (optional):** `POST /api/warehouse/stock/adjust`
```json
{"product_id": 1, "counted_quantity": 9, "reason": "Cycle count found one extra unit"}
```
→ ADJUSTMENT row, balance_after 9

---

## LOGIN 5: ADMIN (again)

Same credentials as LOGIN 1 → **Authorize** → replace.

**G1 Valuation:** `GET /api/reports/reports/valuation` (no body)
→ per-warehouse value = quantity × unit_cost

**G2 Movement analysis:** `GET /api/reports/reports/movement-analysis?from=2026-11-29&to=2026-11-29`
→ product row: issued_quantity 2, classification SLOW

---

## ID cheat line (fill in as you go)

CATEGORY_ID=?, UOM_ID=?, SUPPLIER_ID=?, WAREHOUSE_ID=?, BIN_ID=?, PRODUCT_ID=?, PO_ID=?, PO_ITEM_ID=?