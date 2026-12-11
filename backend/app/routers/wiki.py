import logging
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_active_user
from app.database import get_db
from app.models import AuditLog, User, WikiSource
from app.pipeline import validate_external_url
from app.schemas import WikiSourceCreate, WikiSourceOut
from app.wikiquery import crawl_and_index_wiki

router = APIRouter(prefix="/api/wiki", tags=["wiki"])
logger = logging.getLogger(__name__)


@router.post("/connect", response_model=WikiSourceOut, status_code=status.HTTP_201_CREATED)
def connect_wiki(
    wiki_in: WikiSourceCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        validated_url = validate_external_url(wiki_in.source_url, allow_demo=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    existing = db.query(WikiSource).filter(WikiSource.source_url == validated_url).first()
    if existing:
        raise HTTPException(status_code=400, detail="Wiki source already connected")

    wiki = WikiSource(
        title=wiki_in.title.strip(),
        type=wiki_in.type,
        source_url=validated_url,
        status="Pending",
        owner_id=current_user.id,
    )
    db.add(wiki)
    db.commit()
    db.refresh(wiki)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="WIKI_CONNECT",
            target_type="wiki",
            target_id=wiki.id,
            details=f"Connected Wiki Source: {wiki.title} ({wiki.type})",
        )
    )
    db.commit()

    background_tasks.add_task(crawl_and_index_wiki, wiki.id)
    return wiki


@router.get("/list", response_model=List[WikiSourceOut])
def list_wikis(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return db.query(WikiSource).order_by(WikiSource.created_at.desc()).all()


@router.post("/{wiki_id}/sync")
def sync_wiki(
    wiki_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    wiki = db.query(WikiSource).filter(WikiSource.id == wiki_id).first()
    if not wiki:
        raise HTTPException(status_code=404, detail="Wiki source not found")

    wiki.status = "Pending"
    wiki.error_message = None
    db.commit()

    background_tasks.add_task(crawl_and_index_wiki, wiki.id)
    return {"message": "Syncing triggered in background."}
