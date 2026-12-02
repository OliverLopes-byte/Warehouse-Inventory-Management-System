# Architecture Diagram

This picture describes the **running five-process application**: one API
Gateway and four backend services. Auth, Catalog, and Warehouse each own one
database. Reports composes data from other services and has no database of its
own.

The default local ports are shown; environment configuration can change them.
The three databases may run on one PostgreSQL server, but each is accessed
only by its owning service.

```mermaid
flowchart LR
    Client["Browser or API client"]
    Gateway["API Gateway<br/>port 8000<br/>routing and shared Swagger"]

    subgraph AuthGroup["Auth service · port 8001"]
        Auth["Login, users, JWT issue and introspection"]
        AuthDB[("warehouse_identity<br/>users")]
        Auth --> AuthDB
    end

    subgraph CatalogGroup["Catalog service · port 8002"]
        Catalog["Categories, UOMs, products,<br/>suppliers, warehouses and bins"]
        CatalogDB[("warehouse_catalog<br/>master-data tables")]
        Catalog --> CatalogDB
    end

    subgraph WarehouseGroup["Warehouse service · port 8003"]
        Warehouse["Purchase orders, receipts,<br/>stock balances and movement ledger"]
        OperationsDB[("warehouse_operations<br/>operations tables")]
        Warehouse --> OperationsDB
    end

    subgraph ReportsGroup["Reports service · port 8004"]
        Reports["Alerts, valuation and<br/>movement analysis"]
    end

    Client -->|"public HTTP requests"| Gateway
    Gateway -->|"/api/auth/*"| Auth
    Gateway -->|"/api/catalog/*"| Catalog
    Gateway -->|"/api/warehouse/*"| Warehouse
    Gateway -->|"/api/reports/*"| Reports

    Catalog -.->|"checks caller with token introspection"| Auth
    Warehouse -.->|"checks caller with token introspection"| Auth
    Reports -.->|"checks caller and role"| Auth
    Auth -.->|"checks assigned warehouse when creating a user"| Catalog
    Warehouse -.->|"validates Catalog references"| Catalog
    Reports -.->|"reads products and warehouse details"| Catalog
    Reports -.->|"reads balances and issue totals"| Warehouse

    classDef client fill:#eef2ff,stroke:#4f46e5,color:#111827,stroke-width:1.5px
    classDef service fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e,stroke-width:1.5px
    classDef database fill:#ecfdf5,stroke:#059669,color:#064e3b,stroke-width:1.5px
    class Client client
    class Gateway,Auth,Catalog,Warehouse,Reports service
    class AuthDB,CatalogDB,OperationsDB database
```

## Request and data flow

1. A browser or client sends its request to the Gateway. The Gateway forwards
   the request to the matching backend; it does not own business data or make
   role decisions.
2. Auth verifies login credentials and issues the bearer token. For protected
   requests, Catalog, Warehouse, and Reports ask Auth to validate the current
   account and obtain its role.
3. Catalog is the source of truth for products, suppliers, warehouses, and
   bins. Warehouse calls Catalog's internal API to validate those references;
   it does not query the Catalog database.
4. Warehouse writes purchase orders, receipts, balances, and ledger entries
   to its own database. For example, receiving goods updates the order,
   receipt, balance, and ledger in one Warehouse database transaction.
5. Reports reads internal APIs from Catalog and Warehouse, combines the
   returned data, and sends the report response. It has no reporting database.

Dashed connectors represent service-to-service HTTP calls. These calls go
directly between backend services, not through the public Gateway. They use
the shared service token; user-protected calls also carry a bearer token.

## Important distinction from older proposal docs

Some older files in `docs/` describe a proposed design where reports and alerts
were part of Warehouse and the process count was smaller. This diagram follows
the current source code, where Reports is a separate process and the Gateway
routes to it at `/api/reports`.

## How to display this file

The architecture is written as Mermaid `flowchart` source inside a fenced
`mermaid` block. Use a Mermaid-capable Markdown preview to render the code.
Explain it from left to right: client, Gateway, business services, databases,
then the dashed service-to-service calls.
