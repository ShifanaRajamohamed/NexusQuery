import logging
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import aiofiles
import requests
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import get_current_active_user
from app.config import (
    ALLOWED_UPLOAD_EXTENSIONS,
    DATA_DIR,
    MAX_UPLOAD_SIZE_BYTES,
    VALID_DEPARTMENTS,
    VALID_PERMISSIONS,
)
from app.database import get_db
from app.models import AuditLog, DocumentChunk, KnowledgeItem, Notification, User
from app.pipeline import (
    clean_text,
    extract_text_from_docx,
    extract_text_from_html,
    extract_text_from_pdf,
    extract_text_from_pptx,
    index_knowledge_chunks,
    split_text_into_chunks,
    validate_external_url,
)
from app.schemas import DocumentChunkOut, KnowledgeItemOut

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])
logger = logging.getLogger(__name__)

UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _validate_dept_and_perm(department: str, permission: str) -> None:
    if department not in VALID_DEPARTMENTS:
        raise HTTPException(status_code=400, detail=f"Invalid department: {department}")
    if permission not in VALID_PERMISSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid permission: {permission}")


@router.post("/upload", response_model=KnowledgeItemOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    department: str = Form(...),
    tags: Optional[str] = Form(None),
    permission: str = Form("Public"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    _validate_dept_and_perm(department, permission)

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    safe_filename = Path(file.filename).name
    _, ext = os.path.splitext(safe_filename.lower())
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}",
        )

    content = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB",
        )
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    stored_name = f"{uuid.uuid4().hex}_{safe_filename}"
    file_path = UPLOAD_DIR / stored_name
    async with aiofiles.open(file_path, "wb") as out_file:
        await out_file.write(content)

    pages: List[Tuple[int, str]] = []
    extracted_text = ""
    if ext == ".pdf":
        pages = extract_text_from_pdf(str(file_path))
        extracted_text = "\n".join(text for _, text in pages)
    elif ext == ".docx":
        extracted_text = extract_text_from_docx(str(file_path))
    elif ext == ".pptx":
        extracted_text = extract_text_from_pptx(str(file_path))
    elif ext in {".html", ".htm"}:
        extracted_text = extract_text_from_html(content.decode("utf-8", errors="ignore"))
    else:
        extracted_text = content.decode("utf-8", errors="ignore")

    cleaned_txt = clean_text(extracted_text)
    chunks = split_text_into_chunks(cleaned_txt)
    if not chunks:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Could not extract readable text from the uploaded file")

    db_item = KnowledgeItem(
        title=safe_filename,
        type="file",
        file_path=str(file_path),
        department=department,
        tags=tags,
        owner_id=current_user.id,
        permission=permission,
        status="Approved",
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)

    chunk_entries: List[Tuple[str, Dict[str, Any], Optional[str]]] = []
    for chunk_content in chunks:
        meta_json: Dict[str, Any] = {}
        if pages:
            for page_num, p_text in pages:
                if chunk_content[:100] in p_text:
                    meta_json["page"] = page_num
                    break
        chunk_entries.append((chunk_content, meta_json, department))

    indexed_count = index_knowledge_chunks(db, db_item, chunk_entries)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="DOC_UPLOAD",
            target_type="file",
            target_id=db_item.id,
            details=f"Uploaded and indexed '{safe_filename}' ({indexed_count} chunks)",
        )
    )
    db.add(
        Notification(
            user_id=current_user.id,
            title=f"Indexed: {safe_filename}",
            message=f"Processed {indexed_count} searchable chunks into Knowledge Hub.",
            type="knowledge",
        )
    )
    db.commit()
    return db_item


@router.post("/index-url", response_model=KnowledgeItemOut)
def index_url(
    url: str,
    title: str,
    department: str,
    tags: Optional[str] = None,
    permission: str = "Public",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    _validate_dept_and_perm(department, permission)

    try:
        validated_url = validate_external_url(url, allow_demo=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        response = requests.get(validated_url, headers={"User-Agent": "NexusQueryBot/1.0"}, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {exc}")

    cleaned = clean_text(extract_text_from_html(response.text))
    chunks = split_text_into_chunks(cleaned)
    if not chunks:
        raise HTTPException(status_code=400, detail="URL returned no readable text content")

    db_item = KnowledgeItem(
        title=title.strip() or validated_url,
        type="web",
        source_url=validated_url,
        department=department,
        tags=tags,
        owner_id=current_user.id,
        permission=permission,
        status="Approved",
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)

    chunk_entries: List[Tuple[str, Dict[str, Any], Optional[str]]] = [
        (chunk_content, {"url": validated_url}, department) for chunk_content in chunks
    ]
    indexed_count = index_knowledge_chunks(db, db_item, chunk_entries)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="URL_INDEX",
            target_type="web",
            target_id=db_item.id,
            details=f"Indexed URL '{validated_url}' ({indexed_count} chunks)",
        )
    )
    db.commit()
    return db_item


@router.get("/list", response_model=List[KnowledgeItemOut])
def list_knowledge(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    query = db.query(KnowledgeItem).filter(KnowledgeItem.status == "Approved")
    if current_user.role != "Admin":
        query = query.filter(
            or_(
                KnowledgeItem.permission == "Public",
                (
                    (KnowledgeItem.permission == "Department")
                    & (KnowledgeItem.department == current_user.department)
                ),
            )
        )
    return query.order_by(KnowledgeItem.created_at.desc()).all()


@router.get("/{doc_id}/chunks", response_model=List[DocumentChunkOut])
def get_document_chunks(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    doc = db.query(KnowledgeItem).filter(KnowledgeItem.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if current_user.role != "Admin":
        if doc.permission == "Admin":
            raise HTTPException(status_code=403, detail="Forbidden")
        if doc.permission == "Department" and doc.department != current_user.department:
            raise HTTPException(status_code=403, detail="Forbidden")

    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc_id)
        .order_by(DocumentChunk.id.asc())
        .all()
    )


@router.delete("/{doc_id}", status_code=status.HTTP_200_OK)
def delete_knowledge_item(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    doc = db.query(KnowledgeItem).filter(KnowledgeItem.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if current_user.role != "Admin" and doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the owner or an Admin can delete this item")

    if doc.file_path:
        try:
            Path(doc.file_path).unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("Failed removing file %s: %s", doc.file_path, exc)

    title = doc.title
    db.delete(doc)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="DOC_DELETE",
            target_type="knowledge_item",
            target_id=doc_id,
            details=f"Deleted knowledge item '{title}'",
        )
    )
    db.commit()
    return {"message": f"Deleted '{title}'"}
