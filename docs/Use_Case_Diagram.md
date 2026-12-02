# Use Case Diagram

This diagram shows the main actions for each kind of person or system that
uses the application. It reflects the roles checked by the active endpoint
handlers, rather than the older proposal documents.

The picture uses a Mermaid flowchart with oval action nodes. This is an
easy-to-render use-case view: actors are outside the system boundary, and
actions are inside it.

```mermaid
flowchart LR
    Visitor(["Visitor"])
    User(["Authenticated user"])
    Admin(["ADMIN"])
    Manager(["WAREHOUSE_MANAGER"])
    Clerk(["STORE_CLERK"])
    Service(["Trusted service"])

    subgraph System["Warehouse Inventory Management System"]
        Docs([Open shared API docs])
        Health([Check service health])
        Login([Log in])
        Profile([View own profile])
        Browse([View catalog and warehouses])
        StockRead([View stock balance and ledger])
        UserAdmin([Create, list, or deactivate users])
        CatalogAdmin([Create or update catalog data])
        FacilityAdmin([Create or update warehouses and bins])
        PORead([View purchase orders])
        POManage([Create, close, or cancel purchase orders])
        Receive([Record a goods receipt])
        Issue([Issue stock])
        StockManage([Transfer or adjust stock; set expiry])
        Alerts([View reorder and expiry alerts])
        Reports([View valuation and movement analysis])
        Introspect([Validate a user's bearer token])
        CatalogLookup([Look up products, suppliers, warehouses, and bins])
        ReportData([Read balances and issue totals for reports])
    end

    Visitor --> Docs
    Visitor --> Health
    Visitor --> Login

    User --> Profile
    User --> Browse
    User --> StockRead

    Admin --> UserAdmin
    Admin --> CatalogAdmin
    Admin --> FacilityAdmin
    Admin --> Reports

    Manager --> PORead
    Manager --> POManage
    Manager --> StockManage
    Manager --> Alerts

    Clerk --> PORead
    Clerk --> Receive
    Clerk --> Issue

    Service --> Introspect
    Service --> CatalogLookup
    Service --> ReportData

    classDef actor fill:#eef2ff,stroke:#4f46e5,color:#111827,stroke-width:1.5px
    classDef action fill:#f0fdf4,stroke:#15803d,color:#052e16,stroke-width:1.2px
    class Visitor,User,Admin,Manager,Clerk,Service actor
    class Docs,Health,Login,Profile,Browse,StockRead,UserAdmin,CatalogAdmin,FacilityAdmin,PORead,POManage,Receive,Issue,StockManage,Alerts,Reports,Introspect,CatalogLookup,ReportData action
```

## How to read the roles

- **Visitor:** can open the shared documentation, check health routes, and
  submit credentials to log in. Business routes generally need an active
  account.
- **Authenticated user:** can view their profile, read Catalog data, and read
  stock information. Non-admin stock reads are limited to the user's home
  warehouse.
- **ADMIN:** can manage users and Catalog data, and access valuation and
  movement-analysis reports. The active code does not automatically grant an
  Admin the Warehouse Manager or Store Clerk role.
- **WAREHOUSE_MANAGER:** can manage purchase orders, transfer or adjust stock,
  set expiry dates, and view reorder/expiry alerts. Warehouse-specific work is
  scoped to the manager's home warehouse.
- **STORE_CLERK:** can read their warehouse's purchase orders, record goods
  receipts, and issue stock.
- **Trusted service:** uses the shared `X-Service-Token` to call internal
  routes for identity validation, Catalog reference lookups, and report data.
  These internal routes are not part of the shared Swagger specification.

## How to display this file

The diagram is Mermaid `flowchart` code inside a fenced block. A Mermaid-ready
Markdown preview renders it; the text under the diagram explains role names
and important warehouse limits for a presentation.
