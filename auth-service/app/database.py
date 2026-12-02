from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine():
    return create_engine(
        get_settings().database_url,
        connect_args={"connect_timeout": 3},
        pool_pre_ping=True,
        isolation_level="READ COMMITTED",
    )


def get_db():
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


Database = Annotated[Session, Depends(get_db)]
# ┌──────────────────────┐
# │    FastAPI Route     │
# └──────────┬───────────┘
#            │ creates
#            ▼
# ┌──────────────────────┐
# │       Session        │
# │                      │
# │ • Runs queries       │
# │ • Tracks changes     │
# │ • Commits changes    │
# │ • Rolls back errors  │
# └──────────┬───────────┘
#            │ borrows connection
#            ▼
# ┌──────────────────────┐
# │        Engine        │
# │  Connection Pool     │
# └──────────┬───────────┘
#            │ SQL through psycopg
#            ▼
# ┌──────────────────────┐
# │ PostgreSQL Database  │
# └──────────────────────┘'''