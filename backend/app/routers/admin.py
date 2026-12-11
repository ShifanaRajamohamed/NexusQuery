import logging
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_password_hash, require_admin
from app.config import VALID_ROLES
from app.database import SessionLocal, get_db
from app.models import AuditLog, DocumentChunk, User
from app.pipeline import embedding_model, faiss_manager
from app.schemas import AdminPasswordReset, AuditLogOut, UserOut

router = APIRouter(prefix="/api/admin", tags=["admin"])
logger = logging.getLogger(__name__)


@router.get("/users", response_model=List[UserOut])
def get_all_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(User).order_by(User.id.asc()).all()


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    role: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role specified")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == admin.id and role != "Admin":
        other_admins = db.query(User).filter(User.role == "Admin", User.id != admin.id, User.is_active == True).count()
        if other_admins == 0:
            raise HTTPException(status_code=400, detail="Cannot remove Admin role from the only active administrator")

    old_role = user.role
    user.role = role
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ADMIN_UPDATE_ROLE",
            target_type="user",
            target_id=user_id,
            details=f"Updated role for {user.username} from {old_role} to {role}",
        )
    )
    db.commit()
    return {"message": f"Successfully updated user role to {role}"}


@router.put("/users/{user_id}/status")
def toggle_user_status(
    user_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot change your own active status")

    user.is_active = is_active
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ADMIN_TOGGLE_STATUS",
            target_type="user",
            target_id=user_id,
            details=f"Set status for {user.username} to active={is_active}",
        )
    )
    db.commit()
    return {"message": f"Successfully set user active state to {is_active}"}


@router.post("/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: int,
    payload: AdminPasswordReset,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.hashed_password = get_password_hash(payload.new_password)
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ADMIN_PASSWORD_RESET",
            target_type="user",
            target_id=user_id,
            details=f"Administrator reset password for {user.username}",
        )
    )
    db.commit()
    return {"message": f"Password reset successfully for {user.username}"}


@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = (
        db.query(AuditLog, User.username)
        .outerjoin(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.timestamp.desc())
        .limit(100)
        .all()
    )
    return [
        AuditLogOut(
            id=log.id,
            user_id=log.user_id,
            username=username or "System",
            action=log.action,
            target_type=log.target_type,
            target_id=log.target_id,
            details=log.details,
            timestamp=log.timestamp,
        )
        for log, username in rows
    ]


def rebuild_embedding_index_task() -> None:
    """Rebuilds the entire FAISS index from live DocumentChunk records in its own DB session."""
    db = SessionLocal()
    try:
        logger.info("Starting background FAISS index rebuild...")
        chunks = db.query(DocumentChunk).order_by(DocumentChunk.id.asc()).all()
        if not chunks:
            import numpy as np

            faiss_manager.rebuild(np.zeros((0, embedding_model.dimension), dtype="float32"))
            logger.info("Cleared FAISS index (0 chunks in database).")
            return

        texts = [c.content for c in chunks]
        embeddings = embedding_model.encode(texts)
        faiss_ids = faiss_manager.rebuild(embeddings)

        for i, chunk in enumerate(chunks):
            chunk.faiss_id = faiss_ids[i]
        db.commit()
        logger.info("Rebuilt FAISS index with %d vectors.", len(chunks))
    except Exception as exc:
        logger.exception("Error during FAISS reindex: %s", exc)
        db.rollback()
    finally:
        db.close()


@router.post("/reindex")
def trigger_system_reindex(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    background_tasks.add_task(rebuild_embedding_index_task)
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ADMIN_TRIGGER_REINDEX",
            details="Triggered full FAISS vector database re-index job",
        )
    )
    db.commit()
    return {"message": "Background re-indexing job triggered successfully."}
