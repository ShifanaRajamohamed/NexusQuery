import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_dotenv_if_present() -> None:
    """Loads key=value pairs from .env without overriding existing environment variables."""
    for env_path in (ROOT_DIR / ".env", BASE_DIR / ".env"):
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, val)


_load_dotenv_if_present()

APP_ENV = os.getenv("APP_ENV", "development").lower()
_IS_PROD = APP_ENV == "production"


def _require_secret(var_name: str, min_length: int = 1, dev_ephemeral: bool = False) -> str:
    value = os.getenv(var_name, "").strip()
    if value and len(value) >= min_length:
        return value
    if _IS_PROD:
        raise RuntimeError(
            f"{var_name} must be explicitly configured (min length {min_length}) when APP_ENV=production."
        )
    if dev_ephemeral:
        return secrets.token_urlsafe(max(32, min_length))
    return value


@dataclass(frozen=True)
class Settings:
    app_env: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    cookie_secure: bool
    cookie_samesite: str
    cors_origins: Tuple[str, ...]
    database_url: str
    allow_sqlite_fallback: bool
    mysql_user: str
    mysql_password: str
    mysql_host: str
    mysql_port: str
    mysql_db: str
    faiss_index_path: str
    max_upload_size_bytes: int
    embedding_model_name: str
    chunk_size: int
    chunk_overlap: int
    openai_api_key: str
    openai_model: str
    bootstrap_admin: bool
    default_admin_email: str
    default_admin_password: str
    default_admin_username: str
    default_admin_department: str


def _load_settings() -> Settings:
    bootstrap_admin = os.getenv("BOOTSTRAP_ADMIN", "true" if not _IS_PROD else "false").lower() in (
        "1",
        "true",
        "yes",
    )
    database_url = os.getenv("DATABASE_URL", "").strip()
    mysql_password = "" if database_url else _require_secret("MYSQL_PASSWORD", min_length=8)
    admin_password = (
        _require_secret("DEFAULT_ADMIN_PASSWORD", min_length=8, dev_ephemeral=True)
        if bootstrap_admin
        else os.getenv("DEFAULT_ADMIN_PASSWORD", "").strip()
    )

    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
    cors_origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())

    return Settings(
        app_env=APP_ENV,
        secret_key=_require_secret("JWT_SECRET_KEY", min_length=32, dev_ephemeral=True),
        algorithm="HS256",
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
        refresh_token_expire_days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")),
        cookie_secure=os.getenv("COOKIE_SECURE", "true" if _IS_PROD else "false").lower()
        in ("1", "true", "yes"),
        cookie_samesite=os.getenv("COOKIE_SAMESITE", "lax"),
        cors_origins=cors_origins,
        database_url=database_url,
        allow_sqlite_fallback=os.getenv(
            "ALLOW_SQLITE_FALLBACK",
            "false" if _IS_PROD else "true",
        ).lower()
        in ("1", "true", "yes"),
        mysql_user=os.getenv("MYSQL_USER", "nexus_user"),
        mysql_password=mysql_password,
        mysql_host=os.getenv("MYSQL_HOST", "localhost"),
        mysql_port=os.getenv("MYSQL_PORT", "3306"),
        mysql_db=os.getenv("MYSQL_DB", "nexusquery_db"),
        faiss_index_path=os.getenv("FAISS_INDEX_PATH", str(DATA_DIR / "faiss_index")),
        max_upload_size_bytes=int(os.getenv("MAX_UPLOAD_SIZE_BYTES", str(20 * 1024 * 1024))),
        embedding_model_name=os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2"),
        chunk_size=int(os.getenv("CHUNK_SIZE", "500")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "100")),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        bootstrap_admin=bootstrap_admin,
        default_admin_email=os.getenv("DEFAULT_ADMIN_EMAIL", "admin@nexusquery.ai"),
        default_admin_password=admin_password,
        default_admin_username=os.getenv("DEFAULT_ADMIN_USERNAME", "Admin"),
        default_admin_department=os.getenv("DEFAULT_ADMIN_DEPARTMENT", "Engineering"),
    )


settings = _load_settings()

SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.refresh_token_expire_days
COOKIE_SECURE = settings.cookie_secure
COOKIE_SAMESITE = settings.cookie_samesite
CORS_ORIGINS = list(settings.cors_origins)
DATABASE_URL = settings.database_url
ALLOW_SQLITE_FALLBACK = settings.allow_sqlite_fallback
MYSQL_USER = settings.mysql_user
MYSQL_PASSWORD = settings.mysql_password
MYSQL_HOST = settings.mysql_host
MYSQL_PORT = settings.mysql_port
MYSQL_DB = settings.mysql_db
MYSQL_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
SQLITE_URL = f"sqlite:///{DATA_DIR / 'nexusquery.db'}"
FAISS_INDEX_PATH = settings.faiss_index_path
MAX_UPLOAD_SIZE_BYTES = settings.max_upload_size_bytes
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".md", ".markdown", ".html", ".htm"}
EMBEDDING_MODEL_NAME = settings.embedding_model_name
CHUNK_SIZE = settings.chunk_size
CHUNK_OVERLAP = settings.chunk_overlap
OPENAI_API_KEY = settings.openai_api_key
OPENAI_MODEL = settings.openai_model
BOOTSTRAP_ADMIN = settings.bootstrap_admin
DEFAULT_ADMIN_EMAIL = settings.default_admin_email
DEFAULT_ADMIN_PASSWORD = settings.default_admin_password
DEFAULT_ADMIN_USERNAME = settings.default_admin_username
DEFAULT_ADMIN_DEPARTMENT = settings.default_admin_department

VALID_DEPARTMENTS = ("Engineering", "HR", "Finance", "Operations")
VALID_ROLES = ("Employee", "Team Lead", "Admin")
VALID_PERMISSIONS = ("Public", "Department", "Admin")
