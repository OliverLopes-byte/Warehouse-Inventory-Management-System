from fastapi import APIRouter, status

from app.accounts_service import create_account, deactivate_account
from app.database import Database
from app.schemas import UserCreate, UserOut
from app.security import Admin


router = APIRouter(tags=["Users"])


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: Database, admin: Admin):
    return create_account(body, db)


@router.patch("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(user_id: int, db: Database, admin: Admin):
    return deactivate_account(user_id, db, admin)
