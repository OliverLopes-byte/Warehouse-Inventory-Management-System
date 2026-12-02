from fastapi import APIRouter, status

from app.catalog_service import required_row, save
from app.database import Database
from app.identity_client import Admin
from app.models import Bin, Warehouse
from app.schemas import BinInput, BinOut, WarehouseInput, WarehouseOut


router = APIRouter(tags=["Facilities"])


@router.post("/warehouses", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(body: WarehouseInput, db: Database, admin: Admin):
    values = body.model_dump()
    values["code"] = body.code.strip().upper()
    return save(db, Warehouse(), values)


@router.post("/warehouses/{warehouse_id}/bins", response_model=BinOut, status_code=status.HTTP_201_CREATED)
def create_bin(warehouse_id: int, body: BinInput, db: Database, admin: Admin):
    required_row(db, Warehouse, warehouse_id, "Warehouse")
    return save(db, Bin(warehouse_id=warehouse_id), {"code": body.code.strip().upper()})
