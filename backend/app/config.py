import os
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_ENV = os.getenv("APP_ENV", "development").lower()

_DEV_DEFAULT_SECRET = "nexus-dev-only-secret-change-in-production-32chars"
SECRET_KEY = os.getenv("JWT_SECRET_KEY", _DEV_DEFAULT_SECRET)

if APP_ENV == "production" and (
    not os.getenv("JWT_SECRET_KEY")
    or SECRET_KEY == _DEV_DEFAULT_SECRET
    or len(SECRET_KEY) < 32
):
    raise RuntimeError(
        "JWT_SECRET_KEY must be set to a strong secret (>= 32 characters) when APP_ENV=production."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# CORS Settings
_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
CORS_ORIGINS: List[str] = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# Database Settings
DATABASE_URL = os.getenv("DATABASE_URL", "")
ALLOW_SQLITE_FALLBACK = os.getenv(
    "ALLOW_SQLITE_FALLBACK",
    "true" if APP_ENV != "production" else "false",
).lower() in ("1", "true", "yes")

MYSQL_USER = os.getenv("MYSQL_USER", "nexus_user")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "nexus_password")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = os.getenv("MYSQL_DB", "nexusquery_db")

MYSQL_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
SQLITE_URL = f"sqlite:///{DATA_DIR / 'nexusquery.db'}"

# Vector Store & Upload Settings
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", str(DATA_DIR / "faiss_index"))
MAX_UPLOAD_SIZE_BYTES = int(os.getenv("MAX_UPLOAD_SIZE_BYTES", str(20 * 1024 * 1024)))
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".md", ".markdown", ".html", ".htm"}

# AI & Processing Pipeline Settings
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))

# OpenAI Settings (Optional LLM synthesis)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Bootstrap Admin Settings
BOOTSTRAP_ADMIN = os.getenv("BOOTSTRAP_ADMIN", "true").lower() in ("1", "true", "yes")
DEFAULT_ADMIN_EMAIL = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@nexusquery.ai")
DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "admin123")
DEFAULT_ADMIN_USERNAME = os.getenv("DEFAULT_ADMIN_USERNAME", "Admin")
DEFAULT_ADMIN_DEPARTMENT = os.getenv("DEFAULT_ADMIN_DEPARTMENT", "Engineering")

# Domain Constants
VALID_DEPARTMENTS = ("Engineering", "HR", "Finance", "Operations")
VALID_ROLES = ("Employee", "Team Lead", "Admin")
VALID_PERMISSIONS = ("Public", "Department", "Admin")
