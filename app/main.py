from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.domain  # noqa: F401
from app.api.v1 import auth, role
from app.core.config import settings
from app.core.database import close_db, get_session_factory, init_db
from app.core.seeder import seed


def _async_db_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db(_async_db_url(settings.DATABASE_URL))
    await seed(get_session_factory())
    try:
        yield
    finally:
        await close_db()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_origin_regex=settings.ALLOWED_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Language",
        "X-Request-ID",
        "tenant-code",
        "user-id",
    ],
)

app.include_router(auth.router)
app.include_router(role.router)
app.include_router(role.permissions_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Basic service health check endpoint."""
    return {"status": "ok"}


@app.get("/")
def read_root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "Hello from FastAPI!"}
