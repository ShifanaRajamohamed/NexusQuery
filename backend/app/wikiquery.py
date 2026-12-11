import datetime
import logging
from typing import Any, Dict, List, Optional, Tuple

import requests

from app.database import SessionLocal
from app.models import KnowledgeItem, Notification, WikiSource
from app.pipeline import (
    clean_text,
    extract_text_from_html,
    index_knowledge_chunks,
    split_text_into_chunks,
    validate_external_url,
)

logger = logging.getLogger(__name__)


def generate_demo_wiki_pages() -> List[Dict[str, str]]:
    """Sample wiki pages strictly for explicit demo:// or mock:// sources."""
    return [
        {
            "title": "Engineering Standard Operating Procedures (SOP)",
            "url": "demo://wiki/engineering-sop",
            "content": (
                "Engineering Standard Operating Procedures (SOP)\n"
                "Our frontend uses React with TailwindCSS and our backend uses FastAPI with SQLAlchemy ORM.\n"
                "All Pull Requests require automated test execution and peer review prior to merge."
            ),
            "department": "Engineering",
            "tags": "engineering,sop,standards",
        },
        {
            "title": "Leave and Vacation Policy",
            "url": "demo://wiki/leave-policy",
            "content": (
                "Leave and Vacation Policy\n"
                "Full-time employees receive 25 days of Paid Time Off per year and 10 paid sick days.\n"
                "Submit leave requests at least 2 weeks in advance for vacations longer than 3 days."
            ),
            "department": "HR",
            "tags": "hr,leave,policy",
        },
    ]


def _create_notification(owner_id: Optional[int], title: str, message: str, db) -> None:
    if owner_id is None:
        return
    db.add(Notification(user_id=owner_id, title=title, message=message, type="wiki"))
    db.commit()


def crawl_and_index_wiki(wiki_id: int) -> None:
    """Crawls and indexes a Wiki source in its own background DB session."""
    db = SessionLocal()
    try:
        wiki = db.query(WikiSource).filter(WikiSource.id == wiki_id).first()
        if not wiki:
            logger.error("WikiSource ID %s not found.", wiki_id)
            return

        wiki.status = "Fetching"
        wiki.error_message = None
        db.commit()

        pages: List[Dict[str, str]] = []
        if wiki.source_url.startswith(("demo://", "mock://")):
            pages = generate_demo_wiki_pages()
        else:
            try:
                validated_url = validate_external_url(wiki.source_url, allow_demo=False)
                response = requests.get(
                    validated_url,
                    headers={"User-Agent": "NexusQueryBot/1.0"},
                    timeout=15,
                )
                response.raise_for_status()
            except Exception as exc:
                err_msg = f"Failed to fetch wiki URL: {exc}"
                logger.warning(err_msg)
                wiki.status = "Failed"
                wiki.error_message = err_msg[:500]
                db.commit()
                _create_notification(wiki.owner_id, f"Wiki sync failed: {wiki.title}", err_msg[:200], db)
                return

            extracted = clean_text(extract_text_from_html(response.text))
            if not extracted:
                err_msg = "Fetched page contained no readable text content."
                wiki.status = "Failed"
                wiki.error_message = err_msg
                db.commit()
                _create_notification(wiki.owner_id, f"Wiki sync failed: {wiki.title}", err_msg, db)
                return

            pages.append(
                {
                    "title": wiki.title,
                    "url": wiki.source_url,
                    "content": extracted,
                    "department": "Operations",
                    "tags": f"wiki,{wiki.type.lower()}",
                }
            )

        wiki.status = "Indexing"
        db.commit()

        total_chunks_added = 0
        for page_data in pages:
            k_item = (
                db.query(KnowledgeItem)
                .filter(KnowledgeItem.type == "wiki", KnowledgeItem.source_url == page_data["url"])
                .first()
            )
            if not k_item:
                k_item = KnowledgeItem(
                    title=page_data["title"],
                    type="wiki",
                    source_url=page_data["url"],
                    department=page_data["department"],
                    tags=page_data["tags"],
                    owner_id=wiki.owner_id,
                    version="1.0.0",
                    status="Approved",
                    permission="Public",
                )
                db.add(k_item)
                db.commit()
                db.refresh(k_item)

            chunks = split_text_into_chunks(page_data["content"])
            chunk_entries: List[Tuple[str, Dict[str, Any], Optional[str]]] = [
                (chunk_text, {"url": page_data["url"]}, page_data["department"])
                for chunk_text in chunks
            ]
            total_chunks_added += index_knowledge_chunks(db, k_item, chunk_entries)

        wiki.status = "Ready"
        wiki.error_message = None
        wiki.last_synced = datetime.datetime.now(datetime.timezone.utc)
        db.commit()

        _create_notification(
            wiki.owner_id,
            f"Wiki indexed: {wiki.title}",
            f"Indexed {total_chunks_added} chunks across {len(pages)} page(s).",
            db,
        )
        logger.info("Wiki crawl completed for %s (%d chunks)", wiki.title, total_chunks_added)
    except Exception as exc:
        logger.exception("Error indexing wiki %s: %s", wiki_id, exc)
        db.rollback()
        wiki = db.query(WikiSource).filter(WikiSource.id == wiki_id).first()
        if wiki:
            wiki.status = "Failed"
            wiki.error_message = str(exc)[:500]
            db.commit()
    finally:
        db.close()
