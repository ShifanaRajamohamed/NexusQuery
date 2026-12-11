import datetime
import logging
import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from app.config import DATA_DIR
from app.database import SessionLocal
from app.models import GitRepository, KnowledgeItem, Notification
from app.pipeline import index_knowledge_chunks, validate_external_url

logger = logging.getLogger(__name__)

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".tar", ".gz",
    ".mp4", ".mp3", ".exe", ".dll", ".so", ".dylib", ".pyc", ".woff",
    ".woff2", ".eot", ".ttf", ".db", ".sqlite", ".faiss", ".lock",
}

IGNORE_DIRS = {
    ".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build",
    ".next", ".nuxt", "out", ".idea", ".vscode",
}

MAX_FILE_BYTES = 512 * 1024


def is_binary_file(filepath: str) -> bool:
    _, ext = os.path.splitext(filepath.lower())
    if ext in BINARY_EXTENSIONS:
        return True
    try:
        if os.path.getsize(filepath) > MAX_FILE_BYTES:
            return True
        with open(filepath, "rb") as f:
            chunk = f.read(1024)
            return b"\x00" in chunk
    except OSError:
        return True


def generate_demo_repo_files(repo_path: str) -> None:
    """Creates sample codebase files strictly for explicit demo:// or mock:// repository URLs."""
    os.makedirs(repo_path, exist_ok=True)
    files = {
        "auth.py": (
            "# Auth service using PyJWT\n"
            "import datetime\n"
            "import jwt\n\n"
            "def generate_token(user_id: str, role: str, secret: str) -> str:\n"
            "    payload = {\n"
            "        'sub': user_id,\n"
            "        'role': role,\n"
            "        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1),\n"
            "    }\n"
            "    return jwt.encode(payload, secret, algorithm='HS256')\n"
        ),
        "models.py": (
            "# SQLAlchemy domain models\n"
            "from sqlalchemy import Column, Integer, String\n\n"
            "class Product:\n"
            "    __tablename__ = 'products'\n"
            "    id = Column(Integer, primary_key=True)\n"
            "    name = Column(String(100), nullable=False)\n"
        ),
        "README.md": (
            "# Demo Repository\n"
            "This sample repository demonstrates GitQuery code indexing, file tree browsing, and RAG search.\n"
        ),
    }
    for filename, content in files.items():
        with open(os.path.join(repo_path, filename), "w", encoding="utf-8") as f:
            f.write(content)


def _create_notification(owner_id: Optional[int], title: str, message: str, db) -> None:
    if owner_id is None:
        return
    db.add(Notification(user_id=owner_id, title=title, message=message, type="git"))
    db.commit()


def clone_and_index_repository(repo_id: int) -> None:
    """Clones and indexes a Git repository in its own background DB session."""
    db = SessionLocal()
    try:
        repo = db.query(GitRepository).filter(GitRepository.id == repo_id).first()
        if not repo:
            logger.error("Repository ID %s not found.", repo_id)
            return

        repo.status = "Cloning"
        repo.error_message = None
        db.commit()

        repo_dir = DATA_DIR / "git_clones" / str(repo.id)
        if repo_dir.exists():
            shutil.rmtree(repo_dir)
        repo_dir.mkdir(parents=True, exist_ok=True)

        is_demo = repo.clone_url.startswith(("demo://", "mock://"))
        if is_demo:
            generate_demo_repo_files(str(repo_dir))
        else:
            try:
                validated_url = validate_external_url(repo.clone_url, allow_demo=False, allow_git_ssh=True)
            except ValueError as exc:
                repo.status = "Failed"
                repo.error_message = str(exc)
                db.commit()
                _create_notification(repo.owner_id, f"Git sync failed: {repo.name}", str(exc), db)
                return

            if not shutil.which("git"):
                msg = "git executable is not installed on the server."
                repo.status = "Failed"
                repo.error_message = msg
                db.commit()
                _create_notification(repo.owner_id, f"Git sync failed: {repo.name}", msg, db)
                return

            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"
            try:
                result = subprocess.run(
                    ["git", "clone", "--depth", "1", validated_url, str(repo_dir)],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    env=env,
                )
            except subprocess.TimeoutExpired:
                msg = "Git clone timed out after 120 seconds."
                repo.status = "Failed"
                repo.error_message = msg
                db.commit()
                _create_notification(repo.owner_id, f"Git sync failed: {repo.name}", msg, db)
                return

            if result.returncode != 0:
                err_detail = (result.stderr or result.stdout or "Unknown git clone failure").strip()[:500]
                logger.warning("Git clone failed for %s: %s", repo.clone_url, err_detail)
                repo.status = "Failed"
                repo.error_message = err_detail
                db.commit()
                _create_notification(repo.owner_id, f"Git sync failed: {repo.name}", err_detail, db)
                return

        repo.status = "Indexing"
        db.commit()

        knowledge_item = (
            db.query(KnowledgeItem)
            .filter(KnowledgeItem.type == "git", KnowledgeItem.source_url == repo.clone_url)
            .first()
        )
        if not knowledge_item:
            knowledge_item = KnowledgeItem(
                title=f"Git Repo: {repo.name}",
                type="git",
                source_url=repo.clone_url,
                department="Engineering",
                tags="git,codebase",
                owner_id=repo.owner_id,
                version="1.0.0",
                status="Approved",
                permission="Public",
            )
            db.add(knowledge_item)
            db.commit()
            db.refresh(knowledge_item)

        chunk_entries: List[Tuple[str, Dict[str, Any], Optional[str]]] = []
        for root, dirs, files in os.walk(str(repo_dir)):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            for file in files:
                full_path = os.path.join(root, file)
                if is_binary_file(full_path):
                    continue

                rel_path = os.path.relpath(full_path, str(repo_dir)).replace("\\", "/")
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        code_content = f.read()
                except OSError as exc:
                    logger.warning("Skipping unreadable file %s: %s", full_path, exc)
                    continue

                if not code_content.strip():
                    continue

                lines = code_content.split("\n")
                chunk_lines: List[str] = []
                current_len = 0
                file_chunks: List[Tuple[str, int]] = []

                for line_idx, line in enumerate(lines):
                    chunk_lines.append(line)
                    current_len += len(line)
                    if current_len >= 800 or len(chunk_lines) >= 40:
                        start_line = line_idx - len(chunk_lines) + 2
                        file_chunks.append(("\n".join(chunk_lines), start_line))
                        chunk_lines = chunk_lines[-5:]
                        current_len = sum(len(item) for item in chunk_lines)

                if chunk_lines:
                    start_line = max(1, len(lines) - len(chunk_lines) + 1)
                    file_chunks.append(("\n".join(chunk_lines), start_line))

                lang = os.path.splitext(file)[1][1:]
                for chunk_txt, start_line in file_chunks:
                    meta = {
                        "file_path": rel_path,
                        "start_line": start_line,
                        "end_line": start_line + len(chunk_txt.split("\n")) - 1,
                        "language": lang,
                    }
                    chunk_entries.append((chunk_txt, meta, "Engineering"))

        total_added = index_knowledge_chunks(db, knowledge_item, chunk_entries)
        repo.status = "Ready"
        repo.error_message = None
        repo.last_synced = datetime.datetime.now(datetime.timezone.utc)
        db.commit()

        _create_notification(
            repo.owner_id,
            f"Repository indexed: {repo.name}",
            f"Indexed {total_added} code chunks from {repo.name}.",
            db,
        )
        logger.info("Indexed Git repository %s (%d chunks)", repo.name, total_added)
    except Exception as exc:
        logger.exception("Error indexing repository %s: %s", repo_id, exc)
        db.rollback()
        repo = db.query(GitRepository).filter(GitRepository.id == repo_id).first()
        if repo:
            repo.status = "Failed"
            repo.error_message = str(exc)[:500]
            db.commit()
    finally:
        db.close()
