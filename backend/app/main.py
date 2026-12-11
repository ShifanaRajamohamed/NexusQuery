import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import get_password_hash
from app.config import (
    BOOTSTRAP_ADMIN,
    CORS_ORIGINS,
    DEFAULT_ADMIN_DEPARTMENT,
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    OPENAI_API_KEY,
)
from app.database import Base, SessionLocal, check_db_health, engine, ensure_schema_migrations
from app.models import User
from app.pipeline import embedding_model, faiss_manager
from app.routers import (
    admin,
    analytics,
    auth,
    chat,
    contribute,
    dashboard,
    feed,
    git,
    knowledge,
    notifications,
    wiki,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _bootstrap_admin_user() -> None:
    if not BOOTSTRAP_ADMIN:
        return
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == DEFAULT_ADMIN_EMAIL).first()
        if not existing:
            admin_user = User(
                username=DEFAULT_ADMIN_USERNAME,
                email=DEFAULT_ADMIN_EMAIL,
                hashed_password=get_password_hash(DEFAULT_ADMIN_PASSWORD),
                role="Admin",
                department=DEFAULT_ADMIN_DEPARTMENT,
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
            logger.info("Bootstrapped default Admin account (%s).", DEFAULT_ADMIN_EMAIL)
    except Exception as exc:
        logger.error("Failed to bootstrap default Admin user: %s", exc)
        db.rollback()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Initializing database tables and schema migrations...")
    Base.metadata.create_all(bind=engine)
    ensure_schema_migrations()
    _bootstrap_admin_user()
    yield
    logger.info("Shutting down NexusQuery AI backend.")


app = FastAPI(
    title="NexusQuery AI API",
    description="Enterprise Knowledge Discovery Platform Backend API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(knowledge.router)
app.include_router(git.router)
app.include_router(wiki.router)
app.include_router(chat.router)
app.include_router(contribute.router)
app.include_router(feed.router)
app.include_router(notifications.router)
app.include_router(analytics.router)
app.include_router(admin.router)


@app.get("/")
def home():
    return {
        "status": "online",
        "service": "NexusQuery AI Backend",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    db_ok = check_db_health()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
        "faiss_vectors": faiss_manager.total_vectors,
        "embedding_mode": "semantic" if embedding_model.is_semantic_model else "hash-fallback",
        "llm_synthesis": "openai" if bool(OPENAI_API_KEY) else "local-extractive",
    }
