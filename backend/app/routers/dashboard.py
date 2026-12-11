import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_active_user
from app.config import EMBEDDING_MODEL_NAME, OPENAI_API_KEY, OPENAI_MODEL
from app.database import get_db
from app.models import AuditLog, FeedPost, GitRepository, KnowledgeItem, SearchLog, User
from app.pipeline import embedding_model, faiss_manager

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _activity_category(action: str) -> str:
    upper = action.upper()
    if "GIT" in upper:
        return "git"
    if "WIKI" in upper:
        return "wiki"
    if "CONTRIBUTE" in upper:
        return "contrib"
    return "doc"


@router.get("/metrics")
def get_dashboard_metrics(
    days: int = Query(default=7, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    total_docs = db.query(KnowledgeItem).filter(KnowledgeItem.type.in_(["file", "web"])).count()
    total_repos = db.query(GitRepository).count()
    total_wikis = db.query(KnowledgeItem).filter(KnowledgeItem.type == "wiki").count()
    total_users = db.query(User).filter(User.is_active == True).count()

    now = datetime.datetime.now(datetime.timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_searches = db.query(SearchLog).filter(SearchLog.timestamp >= today_start).count()
    total_searches = db.query(SearchLog).count()

    recent_audits = (
        db.query(AuditLog, User.username)
        .outerjoin(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.timestamp.desc())
        .limit(6)
        .all()
    )
    activities = [
        {
            "id": audit.id,
            "username": username or "System",
            "action": audit.action,
            "type": _activity_category(audit.action),
            "description": audit.details or audit.action,
            "timestamp": audit.timestamp,
        }
        for audit, username in recent_audits
    ]

    window_start = now - datetime.timedelta(days=days)
    popular_rows = (
        db.query(SearchLog.query, func.count(SearchLog.id).label("count"))
        .filter(SearchLog.timestamp >= window_start)
        .group_by(SearchLog.query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(5)
        .all()
    )
    trending = [{"query": q, "count": cnt} for q, cnt in popular_rows]

    trending_posts = (
        db.query(FeedPost)
        .options(joinedload(FeedPost.author), joinedload(FeedPost.comments))
        .order_by(FeedPost.upvotes.desc(), FeedPost.created_at.desc())
        .limit(5)
        .all()
    )
    trending_posts_out = [
        {
            "id": p.id,
            "title": p.title,
            "type": p.type,
            "upvotes": p.upvotes,
            "author_username": p.author.username if p.author else "Anonymous",
            "comment_count": len(p.comments),
            "created_at": p.created_at,
        }
        for p in trending_posts
    ]

    return {
        "total_docs": total_docs,
        "total_repos": total_repos,
        "total_wikis": total_wikis,
        "total_users": total_users,
        "today_searches": today_searches,
        "total_searches": total_searches,
        "activities": activities,
        "trending": trending,
        "trending_posts": trending_posts_out,
    }


@router.get("/system-status")
def get_system_status(current_user: User = Depends(get_current_active_user)):
    return {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_mode": "semantic" if embedding_model.is_semantic_model else "hash-fallback",
        "embedding_dimension": embedding_model.dimension,
        "faiss_vectors": faiss_manager.total_vectors,
        "openai_configured": bool(OPENAI_API_KEY),
        "llm_model": OPENAI_MODEL if OPENAI_API_KEY else "Local Extractive Synthesizer",
    }
