import datetime
import logging
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_active_user, require_team_lead
from app.database import get_db
from app.gitquery import clone_and_index_repository
from app.models import (
    AuditLog,
    Contribution,
    GitRepository,
    KnowledgeItem,
    Notification,
    User,
    WikiSource,
)
from app.pipeline import validate_external_url
from app.schemas import ContributionCreate, ContributionOut, ContributionReview
from app.wikiquery import crawl_and_index_wiki

router = APIRouter(prefix="/api/contribute", tags=["contribute"])
logger = logging.getLogger(__name__)


@router.post("/submit", response_model=ContributionOut, status_code=status.HTTP_201_CREATED)
def submit_contribution(
    contrib_in: ContributionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    validated_url = None
    if contrib_in.source_url:
        try:
            validated_url = validate_external_url(
                contrib_in.source_url,
                allow_demo=True,
                allow_git_ssh=(contrib_in.item_type == "repo"),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    elif contrib_in.item_type in {"repo", "wiki"}:
        raise HTTPException(status_code=400, detail="Source URL is required for repository and wiki contributions")

    contrib = Contribution(
        title=contrib_in.title.strip(),
        item_type=contrib_in.item_type,
        source_url=validated_url,
        department=contrib_in.department,
        tags=contrib_in.tags,
        permission=contrib_in.permission,
        contributor_id=current_user.id,
        status="Pending",
    )
    db.add(contrib)
    db.commit()
    db.refresh(contrib)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="CONTRIBUTE_SUBMIT",
            target_type="contribution",
            target_id=contrib.id,
            details=f"Submitted contribution: {contrib.title} ({contrib.item_type})",
        )
    )
    db.commit()

    return ContributionOut(
        id=contrib.id,
        title=contrib.title,
        item_type=contrib.item_type,
        source_url=contrib.source_url,
        file_path=contrib.file_path,
        department=contrib.department,
        tags=contrib.tags,
        permission=contrib.permission,
        contributor_id=contrib.contributor_id,
        contributor_username=current_user.username,
        status=contrib.status,
        comments=contrib.comments,
        reviewer_id=contrib.reviewer_id,
        reviewed_at=contrib.reviewed_at,
        created_at=contrib.created_at,
    )


@router.get("/list", response_model=List[ContributionOut])
def list_contributions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    query = db.query(Contribution, User.username).outerjoin(
        User, Contribution.contributor_id == User.id
    )
    if current_user.role not in {"Admin", "Team Lead"}:
        query = query.filter(Contribution.contributor_id == current_user.id)

    rows = query.order_by(Contribution.created_at.desc()).all()
    return [
        ContributionOut(
            id=c.id,
            title=c.title,
            item_type=c.item_type,
            source_url=c.source_url,
            file_path=c.file_path,
            department=c.department,
            tags=c.tags,
            permission=c.permission,
            contributor_id=c.contributor_id,
            contributor_username=username or f"User #{c.contributor_id}",
            status=c.status,
            comments=c.comments,
            reviewer_id=c.reviewer_id,
            reviewed_at=c.reviewed_at,
            created_at=c.created_at,
        )
        for c, username in rows
    ]


@router.post("/{contrib_id}/review")
def review_contribution(
    contrib_id: int,
    review: ContributionReview,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_team_lead),
):
    contrib = db.query(Contribution).filter(Contribution.id == contrib_id).first()
    if not contrib:
        raise HTTPException(status_code=404, detail="Contribution not found")

    if contrib.status in {"Approved", "Rejected"}:
        raise HTTPException(status_code=400, detail=f"Contribution has already been {contrib.status.lower()}")

    contrib.status = review.status
    contrib.comments = review.comments
    contrib.reviewer_id = current_user.id
    contrib.reviewed_at = datetime.datetime.now(datetime.timezone.utc)
    db.commit()

    db.add(
        AuditLog(
            user_id=current_user.id,
            action=f"CONTRIBUTE_REVIEW_{review.status.upper()}",
            target_type="contribution",
            target_id=contrib.id,
            details=f"Reviewed contribution '{contrib.title}' -> {review.status}",
        )
    )
    db.add(
        Notification(
            user_id=contrib.contributor_id,
            title=f"Contribution {review.status}: {contrib.title}",
            message=review.comments or f"Reviewed by {current_user.username}.",
            type="contribution",
        )
    )
    db.commit()

    if review.status == "Approved":
        if contrib.item_type == "document":
            if contrib.source_url:
                wiki_temp = (
                    db.query(WikiSource).filter(WikiSource.source_url == contrib.source_url).first()
                )
                if not wiki_temp:
                    wiki_temp = WikiSource(
                        title=contrib.title,
                        type="Wiki",
                        source_url=contrib.source_url,
                        status="Pending",
                        owner_id=contrib.contributor_id,
                    )
                    db.add(wiki_temp)
                    db.commit()
                    db.refresh(wiki_temp)
                background_tasks.add_task(crawl_and_index_wiki, wiki_temp.id)
            else:
                db.add(
                    KnowledgeItem(
                        title=contrib.title,
                        type="file",
                        file_path=contrib.file_path,
                        department=contrib.department,
                        tags=contrib.tags,
                        owner_id=contrib.contributor_id,
                        version="1.0.0",
                        status="Approved",
                        permission=contrib.permission,
                    )
                )
                db.commit()

        elif contrib.item_type == "repo" and contrib.source_url:
            git_repo = (
                db.query(GitRepository).filter(GitRepository.clone_url == contrib.source_url).first()
            )
            if not git_repo:
                git_repo = GitRepository(
                    name=contrib.title,
                    clone_url=contrib.source_url,
                    status="Pending",
                    owner_id=contrib.contributor_id,
                )
                db.add(git_repo)
                db.commit()
                db.refresh(git_repo)
            background_tasks.add_task(clone_and_index_repository, git_repo.id)

        elif contrib.item_type == "wiki" and contrib.source_url:
            wiki = db.query(WikiSource).filter(WikiSource.source_url == contrib.source_url).first()
            if not wiki:
                wiki = WikiSource(
                    title=contrib.title,
                    type="Wiki",
                    source_url=contrib.source_url,
                    status="Pending",
                    owner_id=contrib.contributor_id,
                )
                db.add(wiki)
                db.commit()
                db.refresh(wiki)
            background_tasks.add_task(crawl_and_index_wiki, wiki.id)

    return {"message": f"Contribution status updated to {review.status}."}
