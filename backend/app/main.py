import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.compose import router as compose_router
from app.api.comparison import router as comparison_router
from app.api.contexts import router as contexts_router
from app.api.evaluation import router as evaluation_router
from app.api.history import purge_expired, router as history_router
from app.api.templates import router as templates_router
from app.config import settings
from app.database.database import SessionLocal, init_db
from app.database.seed_data import seed_database_if_empty
from app.security import require_auth

log = logging.getLogger("app")
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()
    if not settings.API_TOKEN:
        log.warning("API_TOKEN is not set: the API is UNAUTHENTICATED (allowed only because APP_ENV=%s)", settings.APP_ENV)
    if settings.APP_ENV != "production":
        init_db()                                  # production uses Alembic migrations
    db = SessionLocal()
    try:
        if settings.APP_ENV != "production":
            seed_database_if_empty(db)
        removed = purge_expired(db)
        if removed:
            log.info("retention: removed %d expired history records", removed)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Context-scoped, evidence-grounded email composition with claim verification.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)

for r in (compose_router, contexts_router, templates_router, history_router, evaluation_router, comparison_router):
    app.include_router(r, prefix=settings.API_PREFIX, dependencies=[Depends(require_auth)])


@app.get("/")
def root():
    """Unauthenticated liveness probe; reveals no data."""
    return {"status": "online", "app": settings.PROJECT_NAME, "version": settings.VERSION,
            "auth_required": bool(settings.API_TOKEN)}
