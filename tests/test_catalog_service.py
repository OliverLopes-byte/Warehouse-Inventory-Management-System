import unittest
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from service_loader import isolated_service


class CatalogProductTests(unittest.TestCase):
    def test_save_product_checks_references_and_normalizes_fields(self):
        with isolated_service("catalog-service"):
            from app.models import Base, Category, UOM, Product
            from app.routers.products import save_product
            from app.schemas import ProductInput

            engine = create_engine("sqlite://")
            try:
                Base.metadata.create_all(engine)
                with Session(engine) as db:
                    category = Category(name="Hardware")
                    uom = UOM(code="EA", description="Each")
                    db.add_all([category, uom])
                    db.commit()

                    body = ProductInput(
                        sku=" sku-17 ",
                        name=" Hex Bolt ",
                        category_id=category.id,
                        uom_id=uom.id,
                        reorder_level=Decimal("5"),
                        unit_cost=Decimal("1.25"),
                    )
                    product = save_product(body, db, Product())

                    self.assertEqual(product.sku, "SKU-17")
                    self.assertEqual(product.name, "Hex Bolt")
                    self.assertEqual(product.category_id, category.id)
                    self.assertEqual(product.uom_id, uom.id)
                    self.assertEqual(product.unit_cost, Decimal("1.25"))
            finally:
                engine.dispose()


if __name__ == "__main__":
    unittest.main()
