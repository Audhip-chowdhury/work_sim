import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.api.v1.router import api_router
from app.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title="WorkSim API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


def _database_unavailable_response() -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Cannot reach the database. Start PostgreSQL (for example `docker compose up db` from the repo root), "
                "then confirm DATABASE_URL in backend/.env matches your server."
            )
        },
    )


@app.exception_handler(OperationalError)
async def database_operational_error_handler(_request: Request, exc: OperationalError) -> JSONResponse:
    """SQLAlchemy-wrapped connection errors."""
    logger.warning("Database operational error: %s", exc)
    return _database_unavailable_response()


@app.exception_handler(ConnectionRefusedError)
async def connection_refused_error_handler(_request: Request, exc: ConnectionRefusedError) -> JSONResponse:
    """Asyncpg often surfaces refused TCP to Postgres as this before SQLAlchemy wraps it."""
    logger.warning("Connection refused (database): %s", exc)
    return _database_unavailable_response()


@app.exception_handler(ProgrammingError)
async def database_programming_error_handler(_request: Request, exc: ProgrammingError) -> JSONResponse:
    """Missing tables/columns — migrations not applied."""
    logger.warning("Database programming error: %s", exc)
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Database schema is missing or out of date. From the backend folder run: alembic upgrade head"
            )
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
