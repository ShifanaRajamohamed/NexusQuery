import logging
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import ALLOW_SQLITE_FALLBACK, DATABASE_URL, MYSQL_URL, SQLITE_URL

logger = logging.getLogger(__name__)

Base = declarative_base()

is_sqlite = False


def _create_db_engine():
    global is_sqlite

    if DATABASE_URL:
        connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
        is_sqlite = DATABASE_URL.startswith("sqlite")
        eng = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Connected to database configured via DATABASE_URL.")
        return eng

    try:
        logger.info("Connecting to MySQL database...")
        eng = create_engine(
            MYSQL_URL,
            pool_pre_ping=True,
            pool_recycle=1800,
            connect_args={"connect_timeout": 3},
        )
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Successfully connected to MySQL database.")
        is_sqlite = False
        return eng
    except (OperationalError, Exception) as exc:
        if not ALLOW_SQLITE_FALLBACK:
            logger.error("MySQL connection failed and ALLOW_SQLITE_FALLBACK=false: %s", exc)
            raise
        logger.warning("MySQL connection failed (%s). Falling back to SQLite at %s", exc, SQLITE_URL)
        is_sqlite = True
        return create_engine(SQLITE_URL, connect_args={"check_same_thread": False})


engine = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def ensure_schema_migrations() -> None:
    """Applies additive schema updates safely for existing databases without Alembic."""
    inspector = inspect(engine)
    for table_name in ("git_repositories", "wiki_sources"):
        if inspector.has_table(table_name):
            cols = {col["name"] for col in inspector.get_columns(table_name)}
            if "error_message" not in cols:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN error_message TEXT"))
                logger.info("Added missing column error_message to %s", table_name)


def check_db_health() -> bool:
    """Returns True if a database round-trip query succeeds."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        return False


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
