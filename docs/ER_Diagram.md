# Entity-Relationship (ER) Diagram

This ER diagram is based on the active SQLAlchemy models. The application has
three databases: Auth, Catalog, and Warehouse Operations. Each diagram below
shows relationships enforced inside that database only.

IDs that point to another service are intentionally **not** drawn as
relationships: they are stored as ordinary values and validated through
service APIs. This keeps the picture faithful to the actual database schema.
For a fuller explanation of those references, see
[DR_Diagram.md](./DR_Diagram.md).

## Auth: `warehouse_identity`

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        int warehouse_id "Catalog warehouse ID; not a local FK"
        boolean is_active
    }
```

## Catalog: `warehouse_catalog`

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

Each product references one category and one unit of measure. Each bin belongs
to one warehouse; bin codes are unique within their warehouse.

## Warehouse Operations: `warehouse_operations`

```mermaid
erDiagram
    PURCHASE_ORDERS {
        int id PK
        string po_no UK
        int supplier_id "Catalog supplier ID; not a local FK"
        int warehouse_id "Catalog warehouse ID; not a local FK"
        string status
        date ordered_on
        decimal total_amount
    }

    PO_ITEMS {
        int id PK
        int po_id FK
        int product_id "Catalog product ID; not a local FK"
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
        int product_id "Catalog product ID; not a local FK"
        decimal qty
        int bin_id "Catalog bin ID; not a local FK"
    }

    STOCK_BALANCES {
        int id PK
        int product_id "Catalog product ID; not a local FK"
        int warehouse_id "Catalog warehouse ID; not a local FK"
        decimal quantity
        int position_seq
        date expiry_on
    }

    STOCK_LEDGER {
        int id PK
        int product_id "Catalog product ID; not a local FK"
        int warehouse_id "Catalog warehouse ID; not a local FK"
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

The local relationships trace an order to its lines, each receipt to its
purchase order and receipt lines, and each receipt line to the order line it
fulfills. A stock balance is one current quantity per product/warehouse pair;
the ledger records the sequence of movements that changed that quantity.

## How to view it

Each database section uses Mermaid's `erDiagram` syntax inside a fenced
`mermaid` block. Open this file in a Markdown preview that supports Mermaid
(for example, GitHub's Markdown renderer or a Mermaid-enabled VS Code
preview). Present the three diagrams separately, and explain that cross-service
IDs are not database foreign keys.
