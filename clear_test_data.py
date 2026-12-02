import argparse
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url


ROOT = Path(__file__).resolve().parent
SERVICES = {
    "auth-service": {
        "database": "warehouse_identity",
        "tables": {"users"},
    },
    "catalog-service": {
        "database": "warehouse_catalog",
        "tables": {"categories", "uoms", "suppliers", "warehouses", "bins", "products"},
    },
    "warehouse-service": {
        "database": "warehouse_operations",
        "tables": {"purchase_orders", "po_items", "grns", "grn_items", "stock_balances", "stock_ledger"},
    },
}
ALEMBIC_TABLE = "alembic_version"
LEDGER_TRIGGER = "stock_ledger_append_only"
LEDGER_FUNCTION = "reject_stock_ledger_change"


class ResetSafetyError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise ResetSafetyError(message)


def get_target(service_name: str):
    service_root = ROOT / service_name
    if not service_root.is_dir():
        fail(f"Unknown service directory: {service_name}")
    sys.path.insert(0, str(service_root))

    from app.config import get_settings

    settings = get_settings()
    url = make_url(settings.database_url)
    expected_database = SERVICES[service_name]["database"]
    if url.database != expected_database:
        fail(
            f"Refusing target database {url.database!r}; expected "
            f"{expected_database!r}. No rows were changed."
        )
    return create_engine(settings.database_url, pool_pre_ping=True), expected_database


def inspect_schema(connection, engine, expected_tables: set[str]) -> list[str]:
    actual_tables = set(inspect(engine).get_table_names())
    expected = expected_tables | {ALEMBIC_TABLE}
    if actual_tables != expected:
        fail(
            "Schema table set differs from the expected service schema; "
            "refusing to clear data. "
            f"Expected {sorted(expected)}, found {sorted(actual_tables)}."
        )
    revision = connection.execute(
        text("SELECT version_num FROM alembic_version")
    ).scalar_one_or_none()
    if revision is None:
        fail("Alembic version metadata is missing; refusing to clear data.")
    return sorted(expected_tables)


def row_counts(connection, tables: list[str]) -> dict[str, int]:
    return {
        table: connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one()
        for table in tables
    }


def check_auth_admin(connection) -> int:
    admin_id = connection.execute(
        text("SELECT min(id) FROM users WHERE role = 'ADMIN'")
    ).scalar_one()
    if admin_id is None:
        fail("No ADMIN account exists; refusing to clear Auth users.")
    admin = connection.execute(
        text(
            "SELECT count(*) FROM users "
            "WHERE id = :admin_id AND role = 'ADMIN' AND password_hash IS NOT NULL"
        ),
        {"admin_id": admin_id},
    ).scalar_one()
    if admin != 1:
        fail("The selected setup admin is missing a password hash.")
    return admin_id


def check_ledger_protection(connection) -> None:
    trigger = connection.execute(
        text(
            "SELECT tgenabled FROM pg_trigger "
            "WHERE tgname = :trigger_name AND NOT tgisinternal"
        ),
        {"trigger_name": LEDGER_TRIGGER},
    ).scalar_one_or_none()
    function_count = connection.execute(
        text("SELECT count(*) FROM pg_proc WHERE proname = :function_name"),
        {"function_name": LEDGER_FUNCTION},
    ).scalar_one()
    if trigger != "O" or function_count != 1:
        fail("The expected enabled stock-ledger trigger/function is missing.")


def run(service_name: str, action: str) -> None:
    metadata = SERVICES[service_name]
    engine, database_name = get_target(service_name)
    try:
        with engine.begin() as connection:
            tables = inspect_schema(connection, engine, metadata["tables"])
            admin_id = check_auth_admin(connection) if service_name == "auth-service" else None
            if service_name == "warehouse-service":
                check_ledger_protection(connection)

            before = row_counts(connection, tables)
            if action == "reset":
                if service_name == "auth-service":
                    connection.execute(
                        text("DELETE FROM users WHERE id <> :admin_id"),
                        {"admin_id": admin_id},
                    )
                elif service_name == "catalog-service":
                    connection.execute(
                        text(
                            "TRUNCATE TABLE products, bins, warehouses, suppliers, "
                            "uoms, categories RESTART IDENTITY"
                        )
                    )
                else:
                    connection.execute(
                        text(
                            "ALTER TABLE stock_ledger "
                            "DISABLE TRIGGER stock_ledger_append_only"
                        )
                    )
                    connection.execute(
                        text(
                            "TRUNCATE TABLE grn_items, grns, stock_ledger, "
                            "stock_balances, po_items, purchase_orders RESTART IDENTITY"
                        )
                    )
                    connection.execute(
                        text(
                            "ALTER TABLE stock_ledger "
                            "ENABLE TRIGGER stock_ledger_append_only"
                        )
                    )

                after = row_counts(connection, tables)
                expected_remaining = (
                    {"users": 1}
                    if service_name == "auth-service"
                    else {table: 0 for table in tables}
                )
                if after != expected_remaining:
                    fail(f"Post-reset row counts are unexpected: {after}")
                if service_name == "auth-service":
                    if check_auth_admin(connection) != admin_id:
                        fail("The setup admin verification failed.")
                if service_name == "warehouse-service":
                    check_ledger_protection(connection)
            else:
                after = before

            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            print(f"{service_name}: database={database_name}; alembic={revision}")
            print(f"  row counts: {after}")
            if admin_id is not None:
                print(f"  retained earliest ADMIN id: {admin_id}")
            if service_name == "warehouse-service":
                print("  stock_ledger_append_only: enabled; function present")
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preflight or clear application rows for the local test databases."
    )
    parser.add_argument("service", choices=sorted(SERVICES))
    parser.add_argument("action", choices=("check", "reset"))
    args = parser.parse_args()
    try:
        run(args.service, args.action)
    except ResetSafetyError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        print(
            f"ERROR: {type(error).__name__}; the operation stopped without "
            "printing database credentials.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
