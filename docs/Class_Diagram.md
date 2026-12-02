# Class Diagram

This is a beginner-focused view of the current SQLAlchemy **data-model
classes**. The classes are grouped by the service that owns them. Each service
has its own database and its own SQLAlchemy base class, so the diagram omits
those repeated implementation details.

Relationships marked `FK` are database foreign keys. Only the Operations
classes `PurchaseOrder`/`POItem` and `GRN`/`GRNItem` also declare Python ORM
relationships for navigating between those objects. IDs pointing to another
service are ordinary values, not object links across databases.

## Auth service

```mermaid
classDiagram
    class User {
        +int id
        +str email
        +str password_hash
        +str full_name
        +str role
        +int? warehouse_id
        +bool is_active
    }

    class Role {
        <<enumeration>>
        ADMIN
        WAREHOUSE_MANAGER
        STORE_CLERK
    }

    User ..> Role : role value
```

`password_hash` is stored for login verification and is not returned in the
normal user response. `warehouse_id` points to a Catalog warehouse by ID.

## Catalog service

```mermaid
classDiagram
    class Category {
        +int id
        +str name
    }

    class UOM {
        +int id
        +str code
        +str description
    }

    class Product {
        +int id
        +str sku
        +str name
        +int category_id
        +int uom_id
        +Decimal reorder_level
        +Decimal unit_cost
        +bool is_deleted
    }

    class Supplier {
        +int id
        +str name
        +str email
        +str phone
        +str address
        +str payment_terms
        +bool is_active
    }

    class Warehouse {
        +int id
        +str code
        +str name
        +str city
        +bool is_active
    }

    class Bin {
        +int id
        +int warehouse_id
        +str code
    }

    Category "1" --> "0..*" Product : category_id FK
    UOM "1" --> "0..*" Product : uom_id FK
    Warehouse "1" --> "0..*" Bin : warehouse_id FK
```

Catalog owns master information used by the rest of the system. A product
references one category and one unit of measure. A bin belongs to one
warehouse.

## Warehouse service

```mermaid
classDiagram
    class PurchaseOrder {
        +int id
        +str po_no
        +int supplier_id
        +int warehouse_id
        +str status
        +date ordered_on
        +Decimal total_amount
        +list~POItem~ items
    }

    class POItem {
        +int id
        +int po_id
        +int product_id
        +Decimal ordered_qty
        +Decimal received_qty
        +Decimal unit_price
        +outstanding_qty() Decimal
    }

    class GRN {
        +int id
        +str grn_no
        +int po_id
        +int received_by
        +datetime received_on
        +str? remark
        +list~GRNItem~ items
    }

    class GRNItem {
        +int id
        +int grn_id
        +int po_item_id
        +int product_id
        +Decimal qty
        +int bin_id
    }

    class StockBalance {
        +int id
        +int product_id
        +int warehouse_id
        +Decimal quantity
        +int position_seq
        +date? expiry_on
    }

    class StockLedger {
        +int id
        +int product_id
        +int warehouse_id
        +str movement_type
        +Decimal qty_delta
        +str reference_type
        +str reference_id
        +Decimal balance_after
        +int position_seq
        +str? reason
        +int created_by
        +datetime created_at
    }

    class POStatus {
        <<enumeration>>
        OPEN
        PARTIAL
        CLOSED
        CANCELLED
    }

    class Movement {
        <<enumeration>>
        RECEIPT
        ISSUE
        TRANSFER_IN
        TRANSFER_OUT
        ADJUSTMENT
    }

    PurchaseOrder "1" --> "0..*" POItem : items / po_id FK
    PurchaseOrder "1" --> "0..*" GRN : po_id FK
    GRN "1" --> "0..*" GRNItem : items / grn_id FK
    POItem "1" --> "0..*" GRNItem : po_item_id FK
    PurchaseOrder ..> POStatus : status value
    StockLedger ..> Movement : movement_type value
```

`POItem.outstanding_qty` is the ordered quantity minus the quantity already
received. Receiving goods uses that value to stop a receipt from exceeding the
order. A stock balance is the current quantity; the ledger is the movement
history used to explain how that quantity changed.

## How to display this file

The code blocks are Mermaid `classDiagram` source. A Markdown renderer with
Mermaid support draws the classes and connectors automatically. Present the
sections in order: users, Catalog master data, then purchase/receiving and
stock classes.
