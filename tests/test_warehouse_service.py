import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

from service_loader import isolated_service


class StockMovementTests(unittest.TestCase):
    def test_write_movement_updates_balance_and_records_ledger_entry(self):
        with isolated_service("warehouse-service"):
            from app.models import Movement
            from app.services.stock import write_movement

            expiry = date(2027, 5, 1)
            balance = SimpleNamespace(
                product_id=42,
                warehouse_id=7,
                quantity=Decimal("5.000"),
                position_seq=3,
                expiry_on=expiry,
            )
            db = MagicMock()

            entry = write_movement(
                db,
                balance,
                Movement.ISSUE,
                Decimal("-1.250"),
                "REQUISITION",
                "REQ-18",
                actor_id=9,
            )

            self.assertEqual(balance.quantity, Decimal("3.750"))
            self.assertEqual(balance.position_seq, 4)
            self.assertEqual(balance.expiry_on, expiry)
            self.assertEqual(entry.movement_type, Movement.ISSUE.value)
            self.assertEqual(entry.qty_delta, Decimal("-1.250"))
            self.assertEqual(entry.balance_after, Decimal("3.750"))
            self.assertEqual(entry.position_seq, 4)
            self.assertEqual(entry.created_by, 9)
            db.add.assert_called_once_with(entry)
            db.flush.assert_called_once_with()

    def test_write_movement_rejects_issue_beyond_available_stock(self):
        with isolated_service("warehouse-service"):
            from fastapi import HTTPException

            from app.models import Movement
            from app.services.stock import write_movement

            balance = SimpleNamespace(
                product_id=42,
                warehouse_id=7,
                quantity=Decimal("1.000"),
                position_seq=3,
                expiry_on=None,
            )
            db = MagicMock()

            with self.assertRaises(HTTPException) as raised:
                write_movement(
                    db,
                    balance,
                    Movement.ISSUE,
                    Decimal("-2.000"),
                    "REQUISITION",
                    "REQ-19",
                    actor_id=9,
                )

            self.assertEqual(raised.exception.status_code, 409)
            self.assertEqual(balance.quantity, Decimal("1.000"))
            self.assertEqual(balance.position_seq, 3)
            db.add.assert_not_called()
            db.flush.assert_not_called()


if __name__ == "__main__":
    unittest.main()
