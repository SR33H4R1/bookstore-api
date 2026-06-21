import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.db.database import SessionLocal
from app.exceptions.exceptions import register_exception_handlers
from app.middleware.middleware import (
    LoggingMiddleware,
    RateLimiterMiddleware,
    RequestMiddleware,
    TimingMiddleware,
)
from app.routers.auth import router as auth_router
from app.routers.books import router as books_router
from app.schemas.schemas import ApiResponse, HealthResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Bookstore API started")
    yield


app = FastAPI(
    title="Bookstore API",
    description="Async FastAPI bookstore with JWT auth, role-based access, and PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(books_router)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_allow_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimiterMiddleware)
app.add_middleware(RequestMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(TimingMiddleware)


@app.get('/', response_model=ApiResponse[HealthResponse])
async def home():
    return ApiResponse(
        data=HealthResponse(
            message='Bookstore API is running',
            status='healthy'
        )
    )


@app.get('/health')
async def health():
    """Liveness probe — the process is up. Does not touch the database."""
    return {"status": "ok"}


@app.get('/ready')
async def ready():
    """Readiness probe — verifies the database is reachable before serving traffic."""
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database not ready") from exc
    return {"status": "ready"}
