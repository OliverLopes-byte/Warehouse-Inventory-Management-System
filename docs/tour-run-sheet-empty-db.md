# Payload-Only Run Sheet: One-Go "Tour" Run (Empty DB)

One continuous run, every value brand new. The "Tour" namespace (TOUR-..., tour@, Toy Tour) has never been used, so nothing collides with earlier toy/EA/V2 records. Do the steps top to bottom in one session.

Every body below is final: the database is empty (only the bootstrapped admin exists), so all IDs are deterministic and already filled in. Nothing to substitute — paste as-is.

**One rule:** if anything still returns 409, change only that one value (e.g. `TOUR-PO-002`) and continue. IDs can only shift if a create is retried after a partial failure — after a retry, re-check the cheat line against the response body before the next step.

## ID cheat line (prefilled — these ARE your IDs on an empty DB)

`CATEGORY_ID=1, UOM_ID=1, SUPPLIER_ID=1, WAREHOUSE_ID=1, BIN_ID=1, PRODUCT_ID=1, MANAGER_ID=2, CLERK_ID=3, PO_ID=1, PO_ITEM_ID=1`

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

→ **CATEGORY_ID = 1**

**A2 UOM:** `POST /api/catalog/uoms`

```json
{"code": "PCS", "description": "Individual pieces"}
```

→ **UOM_ID = 1**

**A3 Supplier:** `POST /api/catalog/suppliers`

```json
{"name": "Toy Tour Trading", "email": "toytour@example.com", "phone": "+1-555-0103", "address": "300 Example Road", "payment_terms": "Net 30", "is_active": true}
```

→ **SUPPLIER_ID = 1**

**A4 Warehouse:** `POST /api/catalog/warehouses`

```json
{"code": "TOUR-WH", "name": "Toy Tour Warehouse", "city": "Tour City", "is_active": true}
```

→ **WAREHOUSE_ID = 1**

**A5 Bin:** `POST /api/catalog/warehouses/1/bins`

```json
{"code": "C-03"}
```

→ **BIN_ID = 1**

**A6 Product:** `POST /api/catalog/products`

```json
{"sku": "TOUR-001", "name": "Demo Tour Bus", "category_id": 1, "uom_id": 1, "reorder_level": 12, "unit_cost": 5.75}
```

→ **PRODUCT_ID = 1**

**Verify:** `GET /api/catalog/products?sku=TOUR-001&page=1&size=25`

---

## ADMIN: create users

**B1 Manager:** `POST /api/auth/users`

```json
{"email": "manager.tour@example.com", "password": "Manager-Tour-27!", "full_name": "Toy Tour Manager", "role": "WAREHOUSE_MANAGER", "warehouse_id": 1}
```

→ **MANAGER_ID = 2** (admin is user 1). Response contains no password field.

**B2 Clerk:** `POST /api/auth/users`

```json
{"email": "clerk.tour@example.com", "password": "Clerk-Tour-27!", "full_name": "Toy Tour Clerk", "role": "STORE_CLERK", "warehouse_id": 1}
```

→ **CLERK_ID = 3**

**Verify:** Use each `POST /api/auth/users` response and then sign in as the
created account. The public user-list operation is not part of the API.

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

Expected: `status: OPEN`, `total_amount: 57.50` (10 × 5.75). First item's `id` → **PO_ITEM_ID = 1**, **PO_ID = 1**.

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

PO becomes `CLOSED`.

**Verify:** `GET /api/warehouse/stock/balance?product_id=1` → quantity 10
**Verify:** `GET /api/warehouse/stock/ledger?product_id=1` → RECEIPT row, `balance_after` 10

**D2 Issue:** `POST /api/warehouse/stock/issue`

```json
{"product_id": 1, "quantity": 2, "requisition_no": "TOUR-REQ-001"}
```

Response: `ISSUE`, `qty_delta: -2`, `balance_after: 8`.

**Verify:** `GET /api/warehouse/stock/balance?product_id=1` → quantity 8

---

## CLERK: failure demos (same token)

**E1 → 409:** `POST /api/warehouse/stock/issue`

```json
{"product_id": 1, "quantity": 99, "requisition_no": "TOUR-FAIL-99"}
```

Balance stays 8 — prove with the balance read.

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
→ row for TOUR-001: quantity 8, reorder_level 12, auto-scoped to your warehouse.

**F2 Adjust (optional):** `POST /api/warehouse/stock/adjust`

```json
{"product_id": 1, "counted_quantity": 9, "reason": "Cycle count found one extra unit"}
```

→ ADJUSTMENT row, delta +1, `balance_after` 9.

---

## LOGIN 5: ADMIN (again)

Same credentials as LOGIN 1 → **Authorize** → replace.

**G1 Valuation:** `GET /api/reports/reports/valuation` (no body)
→ TOUR-WH row: value = quantity × 5.75.

**G2 Movement analysis:** `GET /api/reports/reports/movement-analysis?from=2026-11-29&to=2026-11-29`
→ product row: `issued_quantity: 2`, `classification: SLOW`.

---

## Zero-conflict note

This is a **one-go "Tour" run**: every name, code, SKU, email, and document number uses the fresh **"Tour" namespace**, which has never been used in any earlier run, so nothing collides with the old toy/EA/V2 records. Do the steps top to bottom in one session. If a create still returns 409, change only that one value (e.g. `TOUR-PO-002`) and continue.

## Emergency fixes mid-recording

| Symptom | Fix | Keep saying |
|---|---|---|
| 409 on any create | That name/code/SKU/email/number already exists. Change it (e.g. TOUR-PO-002) and resubmit. Do NOT reset the database. | "Names are unique constraints, so a repeat conflicts; I'll use a fresh number." |
| 503 when opening /docs | One of the four services is down. Check the health URLs 8001-8004 and restart that window. | "The Gateway needs all four services' OpenAPI documents to build this shared page." |
| 401 after switching users | The old token is stale or you pasted the wrong one. Log in again, copy ONLY the access_token value. | "Tokens are short-lived by design; that is why introspect reloads the user each time." |
| Pasted wrong ID in a body | Expect 404 or 422. Correct the ID from the cheat line and resubmit. | "A wrong reference fails cleanly; nothing partial is written." |
