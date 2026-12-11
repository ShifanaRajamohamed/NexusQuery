import asyncio
import json
import logging
import time
from typing import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth import get_current_active_user
from app.database import get_db
from app.models import AuditLog, User
from app.schemas import SearchQuery, SearchResultOut
from app.search import generate_ai_answer, log_search, run_hybrid_search

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/query", response_model=SearchResultOut)
def query_knowledge_base(
    payload: SearchQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    start_time = time.time()
    citations = run_hybrid_search(payload.query, db, current_user=current_user, limit=5)
    answer, confidence, follow_ups = generate_ai_answer(payload.query, citations)

    elapsed = int((time.time() - start_time) * 1000)
    failed = len(citations) == 0
    log_search(current_user.id, payload.query, answer, elapsed, confidence, failed, db)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="AI_SEARCH",
            details=f"Query: '{payload.query[:60]}' | Confidence: {int(confidence * 100)}%",
        )
    )
    db.commit()

    return {
        "answer": answer,
        "confidence_score": confidence,
        "citations": citations,
        "related_questions": follow_ups,
    }


@router.post("/stream")
async def query_knowledge_base_stream(
    payload: SearchQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    start_time = time.time()
    citations = run_hybrid_search(payload.query, db, current_user=current_user, limit=5)
    answer, confidence, follow_ups = generate_ai_answer(payload.query, citations)

    elapsed = int((time.time() - start_time) * 1000)
    failed = len(citations) == 0
    log_search(current_user.id, payload.query, answer, elapsed, confidence, failed, db)

    async def event_generator() -> AsyncGenerator[str, None]:
        words = answer.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield f"data: {json.dumps({'token': token})}\n\n"
            await asyncio.sleep(0.015)

        final_payload = {
            "done": True,
            "confidence_score": confidence,
            "citations": citations,
            "related_questions": follow_ups,
        }
        yield f"data: {json.dumps(final_payload)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
