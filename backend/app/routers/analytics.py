import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_active_user
from app.database import get_db
from app.models import DocumentChunk, SearchLog, User
from app.pipeline import faiss_manager

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def get_analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    total_searches = db.query(SearchLog).count()

    failed_filter = (SearchLog.failed_search == True) | (SearchLog.confidence_score < 0.25)
    failed_searches = db.query(SearchLog).filter(failed_filter).count()

    recent_failures = (
        db.query(SearchLog)
        .filter(failed_filter)
        .order_by(SearchLog.timestamp.desc())
        .limit(10)
        .all()
    )
    failed_queries = [
        {
            "id": item.id,
            "query": item.query,
            "confidence_score": round(item.confidence_score or 0.0, 2),
            "reason": "No matching indexed sources" if item.failed_search else "Low retrieval confidence",
            "timestamp": item.timestamp,
        }
        for item in recent_failures
    ]

    avg_response_time = db.query(func.avg(SearchLog.response_time_ms)).scalar() or 0.0

    dept_rows = (
        db.query(User.department, func.count(SearchLog.id))
        .join(SearchLog, User.id == SearchLog.user_id)
        .group_by(User.department)
        .all()
    )
    dept_queries_data = [{"department": dept, "queries": cnt} for dept, cnt in dept_rows]

    success_rate = (
        100.0 if total_searches == 0 else ((total_searches - failed_searches) / total_searches) * 100.0
    )

    total_chunks = db.query(DocumentChunk).count()

    popular_rows = (
        db.query(SearchLog.query, func.count(SearchLog.id).label("count"))
        .group_by(SearchLog.query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(5)
        .all()
    )
    popular_topics = [{"topic": topic, "count": count} for topic, count in popular_rows]

    return {
        "total_searches": total_searches,
        "failed_searches": failed_searches,
        "failed_queries": failed_queries,
        "success_rate": round(success_rate, 2),
        "average_response_time_ms": round(float(avg_response_time), 2),
        "department_queries": dept_queries_data,
        "popular_topics": popular_topics,
        "faiss_total_vectors": faiss_manager.total_vectors,
        "total_document_chunks": total_chunks,
    }


@router.get("/searches-over-time")
def get_searches_over_time(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    today = datetime.datetime.now(datetime.timezone.utc).date()
    date_list = [today - datetime.timedelta(days=i) for i in range(6, -1, -1)]

    over_time = []
    for day in date_list:
        start_dt = datetime.datetime.combine(day, datetime.time.min, tzinfo=datetime.timezone.utc)
        end_dt = start_dt + datetime.timedelta(days=1)
        count = (
            db.query(SearchLog)
            .filter(SearchLog.timestamp >= start_dt, SearchLog.timestamp < end_dt)
            .count()
        )
        over_time.append({"date": day.strftime("%Y-%m-%d"), "searches": count})

    return over_time
