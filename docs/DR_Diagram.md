# Database Relationship (DR) Diagram

This diagram describes the database tables in the **active application**:
Auth owns the identity database, Catalog owns the catalog database, and
Warehouse owns the operations database. Reports and the API Gateway do not
own databases.

Read each section as a separate database. A solid connector in a diagram is a
real foreign key stored and enforced inside that one database. Cross-service
IDs are listed after the diagrams because they are **not** database foreign
keys.

## 1. Auth database: `warehouse_identity`

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        int warehouse_id "Catalog ID; not a local FK"
        boolean is_active
    }
```

`role` is one of `ADMIN`, `WAREHOUSE_MANAGER`, or `STORE_CLERK`. A user's
`warehouse_id` refers to a warehouse owned by Catalog; Auth stores the ID and
asks Catalog to validate it when assigning a warehouse.

## 2. Catalog database: `warehouse_catalog`

```mermaid
erDiagram
    CATEGORIES {
        int id PK
        string name UK
    }

    UOMS {
        int id PK
        string code UK
        string description
    }

    PRODUCTS {
        int id PK
        string sku UK
        string name
        int category_id FK
        int uom_id FK
        decimal reorder_level
        decimal unit_cost
        boolean is_deleted
    }

    SUPPLIERS {
        int id PK
        string name
        string email
        string phone
        string address
        string payment_terms
        boolean is_active
    }

    WAREHOUSES {
        int id PK
        string code UK
        string name
        string city
        boolean is_active
    }

    BINS {
        int id PK
        int warehouse_id FK
        string code
    }

    CATEGORIES ||--o{ PRODUCTS : categorizes
    UOMS ||--o{ PRODUCTS : measures
    WAREHOUSES ||--o{ BINS : contains
```

The database also enforces that a bin code is unique within its warehouse.
Products can be archived with `is_deleted`; suppliers and warehouses have an
`is_active` flag.

## 3. Warehouse Operations database: `warehouse_operations`

```mermaid
erDiagram
    PURCHASE_ORDERS {
        int id PK
        string po_no UK
        int supplier_id "Catalog ID; not a local FK"
        int warehouse_id "Catalog ID; not a local FK"
        string status
        date ordered_on
        decimal total_amount
    }

    PO_ITEMS {
        int id PK
        int po_id FK
        int product_id "Catalog ID; not a local FK"
        decimal ordered_qty
        decimal received_qty
        decimal unit_price
    }

    GRNS {
        int id PK
        string grn_no UK
        int po_id FK
        int received_by "Auth user ID; not a local FK"
        datetime received_on
        string remark
    }

    GRN_ITEMS {
        int id PK
        int grn_id FK
        int po_item_id FK
        int product_id "Catalog ID; not a local FK"
        decimal qty
        int bin_id "Catalog ID; not a local FK"
    }

    STOCK_BALANCES {
        int id PK
        int product_id "Catalog ID; not a local FK"
        int warehouse_id "Catalog ID; not a local FK"
        decimal quantity
        int position_seq
        date expiry_on
    }

    STOCK_LEDGER {
        int id PK
        int product_id "Catalog ID; not a local FK"
        int warehouse_id "Catalog ID; not a local FK"
        string movement_type
        decimal qty_delta
        string reference_type
        string reference_id
        decimal balance_after
        int position_seq
        string reason
        int created_by "Auth user ID; not a local FK"
        datetime created_at
    }

    PURCHASE_ORDERS ||--o{ PO_ITEMS : has
    PURCHASE_ORDERS ||--o{ GRNS : receives
    GRNS ||--o{ GRN_ITEMS : contains
    PO_ITEMS ||--o{ GRN_ITEMS : received_as
```

`stock_balances` has one row per product and warehouse, enforced by a unique
pair of IDs; it is not a per-bin balance. `stock_ledger` records each stock
movement as a history entry. Both refer to Catalog and Auth IDs as values, not
foreign keys.

## Cross-database references

These are IDs that one service stores for records owned by another service.
The relationship is checked through that service's internal HTTP API where
needed; PostgreSQL cannot enforce it as a foreign key.

| Owning table and field | Record identified in | Meaning |
| --- | --- | --- |
| `users.warehouse_id` | Catalog `warehouses.id` | User's assigned warehouse |
| `purchase_orders.supplier_id` | Catalog `suppliers.id` | Supplier for the order |
| `purchase_orders.warehouse_id` | Catalog `warehouses.id` | Destination warehouse |
| `po_items.product_id` | Catalog `products.id` | Product being ordered |
| `grns.received_by` | Auth `users.id` | User who received the goods |
| `grn_items.product_id`, `grn_items.bin_id` | Catalog `products.id`, `bins.id` | Product and receiving bin |
| `stock_balances.product_id`, `stock_balances.warehouse_id` | Catalog `products.id`, `warehouses.id` | Product/warehouse stock position |
| `stock_ledger.product_id`, `stock_ledger.warehouse_id` | Catalog `products.id`, `warehouses.id` | Product/warehouse movement |
| `stock_ledger.created_by` | Auth `users.id` | User who recorded the movement |

## How to display this file

Each diagram is Mermaid source inside a fenced `mermaid` code block. A
Mermaid-capable Markdown preview renders the code as a diagram; without that
support, the code remains readable as text. Use the headings to present the
three databases separately, then explain the cross-database table to show why
their IDs are not foreign keys.
