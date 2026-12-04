import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from service_loader import isolated_service


class AuthAccountTests(unittest.TestCase):
    def test_create_account_persists_normalized_user_and_password_hash(self):
        with isolated_service("auth-service"):
            from app.accounts_service import create_account
            from app.models import Base, Role
            from app.schemas import UserCreate
            from app.security import passwords

            engine = create_engine("sqlite://")
            try:
                Base.metadata.create_all(engine)
                body = UserCreate(
                    email="Admin@Example.com",
                    password="correct-horse-battery-staple",
                    full_name=" Warehouse Admin ",
                    role=Role.ADMIN,
                )

                with Session(engine) as db:
                    user = create_account(body, db)

                    self.assertGreater(user.id, 0)
                    self.assertEqual(user.email, "admin@example.com")
                    self.assertEqual(user.full_name, "Warehouse Admin")
                    self.assertEqual(user.role, Role.ADMIN.value)
                    self.assertTrue(
                        passwords.verify(
                            "correct-horse-battery-staple",
                            user.password_hash,
                        )
                    )
            finally:
                engine.dispose()

    def test_non_admin_account_requires_home_warehouse(self):
        with isolated_service("auth-service"):
            from fastapi import HTTPException

            from app.accounts_service import create_account
            from app.models import Role
            from app.schemas import UserCreate

            body = UserCreate(
                email="clerk@example.com",
                password="correct-horse-battery-staple",
                full_name="Store Clerk",
                role=Role.STORE_CLERK,
            )

            with self.assertRaises(HTTPException) as raised:
                create_account(body, db=None)

            self.assertEqual(raised.exception.status_code, 422)
            self.assertEqual(
                raised.exception.detail,
                "A manager or clerk needs a home warehouse.",
            )


if __name__ == "__main__":
    unittest.main()
