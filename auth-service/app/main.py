from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import get_settings
from app.database import get_engine
from app.routers import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings()
    yield


app = FastAPI(title="Warehouse Auth Service", version="1.0.0", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(IntegrityError)
async def integrity_error(request: Request, error: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "This change conflicts with an existing record."})
#An integrity error means a database constraint was violated. Examples include a duplicate unique email or an invalid role/warehouse combination.

@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    details = [{key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": details})
#A 422 response means the server understood the request format but rejected invalid field values.

@app.get("/health", tags=["Status"], include_in_schema=False)
def health():
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Identity database is unavailable.") from None
    return {"status": "ok", "database": "reachable"}
# #GET /health
#   -> get or create the SQLAlchemy engine
#   -> open one database connection
#   -> execute "SELECT 1"
#   -> close the connection
#   -> return a successful JSON result