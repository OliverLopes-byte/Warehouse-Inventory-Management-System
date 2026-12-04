# Project Relationship Diagram

This page joins the active application's runtime service relationships with
its data relationships. It is based on the current service models and clients,
not the older monolith or proposed-design documents.

The project runs five FastAPI processes. Auth, Catalog, and Warehouse each
own a separate PostgreSQL database. The Gateway and Reports have no database.
The [ER diagram](./ER_Diagram.md) gives the per-database table details; the
[architecture diagram](./Architecture_Diagram.md) focuses on service
boundaries and request routing.

## 1. Runtime service relationships

```mermaid
flowchart LR
    Client["Browser or API client"]
    Gateway["API Gateway<br/>port 8000<br/>shared Swagger and routing"]

    subgraph AuthGroup["Auth service · port 8001"]
        Auth["Login, users,<br/>JWT issue and introspection"]
        AuthDB[("warehouse_identity<br/>users")]
        Auth --> AuthDB
    end

    subgraph CatalogGroup["Catalog service · port 8002"]
        Catalog["Categories, UOMs, products,<br/>suppliers, warehouses, bins"]
        CatalogDB[("warehouse_catalog<br/>catalog tables")]
        Catalog --> CatalogDB
    end

    subgraph WarehouseGroup["Warehouse service · port 8003"]
        Warehouse["Purchase orders, receipts,<br/>stock balances and ledger"]
        WarehouseDB[("warehouse_operations<br/>operations tables")]
        Warehouse --> WarehouseDB
    end

    subgraph ReportsGroup["Reports service · port 8004"]
        Reports["Alerts, valuation<br/>and movement analysis"]
    end

    Client --> Gateway
    Gateway -->|"/api/auth/*"| Auth
    Gateway -->|"/api/catalog/*"| Catalog
    Gateway -->|"/api/warehouse/*"| Warehouse
    Gateway -->|"/api/reports/*"| Reports

    Catalog -.->|"token introspection"| Auth
    Warehouse -.->|"token introspection"| Auth
    Reports -.->|"token introspection"| Auth
    Auth -.->|"validate assigned warehouse"| Catalog
    Warehouse -.->|"validate Catalog references"| Catalog
    Reports -.->|"read products and warehouses"| Catalog
    Reports -.->|"read balances and issue totals"| Warehouse
```

Solid arrows show public request routing or a service's access to its own
database. Dashed arrows show direct service-to-service HTTP calls; these
bypass the Gateway. Protected service calls use the shared service token, and
user-protected requests also carry the user's bearer token. Reports composes
responses from other services and does not persist report data.

## 2. Project-wide data relationships

This map includes every current model table across the three databases.
**Solid arrows are real local database foreign keys. Dashed arrows are remote
IDs** validated or used through service APIs; they are not database foreign
keys. Arrows point from the referenced entity to the table holding its key.
In each arrow label, `1:N` means one referenced row can be referenced by
many rows.

```mermaid
flowchart LR
    subgraph AuthDB["Auth database · warehouse_identity"]
        USERS["users<br/>id PK · email unique<br/>role · warehouse_id*"]
    end

    subgraph CatalogDB["Catalog database · warehouse_catalog"]
        CATEGORIES["categories<br/>id PK · name unique"]
        UOMS["uoms<br/>id PK · code unique"]
        PRODUCTS["products<br/>id PK · sku unique<br/>category_id FK · uom_id FK"]
        SUPPLIERS["suppliers<br/>id PK"]
        WAREHOUSES["warehouses<br/>id PK · code unique"]
        BINS["bins<br/>id PK · warehouse_id FK<br/>unique warehouse/code"]
    end

    subgraph OperationsDB["Warehouse database · warehouse_operations"]
        PURCHASE_ORDERS["purchase_orders<br/>id PK · po_no unique<br/>supplier_id* · warehouse_id*"]
        PO_ITEMS["po_items<br/>id PK · po_id FK<br/>product_id*"]
        GRNS["grns<br/>id PK · po_id FK<br/>received_by*"]
        GRN_ITEMS["grn_items<br/>id PK · grn_id FK · po_item_id FK<br/>product_id* · bin_id*"]
        STOCK_BALANCES["stock_balances<br/>id PK · product_id* · warehouse_id*<br/>unique product/warehouse"]
        STOCK_LEDGER["stock_ledger<br/>id PK · product_id* · warehouse_id*<br/>created_by* · movement history"]
    end

    CATEGORIES -->|"1:N · category_id FK"| PRODUCTS
    UOMS -->|"1:N · uom_id FK"| PRODUCTS
    WAREHOUSES -->|"1:N · warehouse_id FK"| BINS
    PURCHASE_ORDERS -->|"1:N · po_id FK"| PO_ITEMS
    PURCHASE_ORDERS -->|"1:N · po_id FK"| GRNS
    GRNS -->|"1:N · grn_id FK"| GRN_ITEMS
    PO_ITEMS -->|"1:N · po_item_id FK"| GRN_ITEMS

    WAREHOUSES -.->|"users.warehouse_id · remote ID"| USERS
    SUPPLIERS -.->|"purchase_orders.supplier_id · remote ID"| PURCHASE_ORDERS
    WAREHOUSES -.->|"purchase_orders.warehouse_id · remote ID"| PURCHASE_ORDERS
    PRODUCTS -.->|"po_items.product_id · remote ID"| PO_ITEMS
    USERS -.->|"grns.received_by · remote ID"| GRNS
    PRODUCTS -.->|"grn_items.product_id · remote ID"| GRN_ITEMS
    BINS -.->|"grn_items.bin_id · remote ID"| GRN_ITEMS
    PRODUCTS -.->|"stock_balances.product_id · remote ID"| STOCK_BALANCES
    WAREHOUSES -.->|"stock_balances.warehouse_id · remote ID"| STOCK_BALANCES
    PRODUCTS -.->|"stock_ledger.product_id · remote ID"| STOCK_LEDGER
    WAREHOUSES -.->|"stock_ledger.warehouse_id · remote ID"| STOCK_LEDGER
    USERS -.->|"stock_ledger.created_by · remote ID"| STOCK_LEDGER
```

`*` marks a cross-service ID stored as an ordinary column, not a local
foreign key. The services own their data independently; no service joins
another service's database.

Auth roles are `ADMIN`, `WAREHOUSE_MANAGER`, and `STORE_CLERK`. The
`warehouse_id` is nullable for an Admin and required for the other roles.

## 3. Following the data through a warehouse workflow

1. A user signs in through the Gateway. Auth stores the user and role. A
   user's optional `warehouse_id` refers to a Catalog warehouse; Auth asks
   Catalog to validate a warehouse assignment rather than enforcing a
   cross-database foreign key.
2. A manager creates a purchase order. Warehouse checks the supplier,
   warehouse, and products through Catalog's internal API, then stores the
   `purchase_orders` row and its `po_items` in the operations database.
3. A clerk records a goods receipt. The `grns` row belongs to its purchase
   order; each `grn_items` row points to both its GRN and the PO line it
   fulfills. Warehouse validates the receiving bin with Catalog.
4. Receipt processing updates the PO line's received quantity, the
   product/warehouse `stock_balances` position, and appends a
   `stock_ledger` movement. These operations records are written within
   Warehouse's database boundary.
5. Issues, transfers, and adjustments also change stock and append ledger
   movements. The balance is the current quantity; the ledger is the movement
   history. A balance is per product and warehouse, **not per bin**.
6. Reports reads the owning services' APIs: reorder and expiry alerts combine
   Catalog product data with Warehouse balances; valuation combines balances
   with Catalog product costs and warehouse details; movement analysis uses
   Warehouse issue totals and Catalog product data.

`stock_ledger.reference_type` and `reference_id` are descriptive reference
values, not foreign keys. The schema therefore does not draw a direct ledger
relationship to a GRN, transfer, or other source document. The actual
movement provenance must be interpreted from those values and the workflow
that created the entry.

## Reading the diagram

- The Auth, Catalog, and Warehouse boxes are separate databases, even if they
  run on the same PostgreSQL server.
- Solid data arrows are constraints enforced by the local database. A
  cross-service reference is drawn dashed so it cannot be mistaken for a
  foreign key.
- The runtime diagram shows API Gateway routes and internal service calls.
  Internal calls go directly to the owning service, not back through the
  Gateway.
- Open the Markdown preview in a renderer with Mermaid support to see both
  diagrams.
