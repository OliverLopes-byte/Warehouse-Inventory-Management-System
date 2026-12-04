import unittest
from decimal import Decimal
from unittest.mock import patch

from service_loader import isolated_service


class ReportValuationTests(unittest.TestCase):
    def test_valuation_totals_stock_value_and_sorts_warehouses(self):
        with isolated_service("reports-service"):
            from app.report_service import valuation

            with (
                patch(
                    "app.report_service.products",
                    return_value=[
                        {"id": 11, "unit_cost": "2.50"},
                        {"id": 12, "unit_cost": "1.25"},
                    ],
                ),
                patch(
                    "app.report_service.warehouses",
                    return_value=[
                        {"id": 7, "code": "WH-B", "name": "West"},
                        {"id": 3, "code": "WH-A", "name": "East"},
                    ],
                ),
                patch(
                    "app.report_service.balances",
                    return_value=[
                        {"product_id": 11, "warehouse_id": 7, "quantity": "3"},
                        {"product_id": 12, "warehouse_id": 3, "quantity": "4"},
                    ],
                ),
            ):
                result = valuation()

            self.assertEqual(
                result,
                [
                    {
                        "warehouse_id": 3,
                        "warehouse_code": "WH-A",
                        "warehouse_name": "East",
                        "value": Decimal("5.00"),
                    },
                    {
                        "warehouse_id": 7,
                        "warehouse_code": "WH-B",
                        "warehouse_name": "West",
                        "value": Decimal("7.50"),
                    },
                ],
            )


if __name__ == "__main__":
    unittest.main()
