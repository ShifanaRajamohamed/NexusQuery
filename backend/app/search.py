import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import OPENAI_API_KEY, OPENAI_MODEL
from app.models import DocumentChunk, KnowledgeItem, SearchLog, User
from app.pipeline import embedding_model, faiss_manager

logger = logging.getLogger(__name__)


def tokenize(text: str) -> List[str]:
    return [w.lower() for w in re.findall(r"\b\w{2,20}\b", text)]


def reciprocal_rank_fusion(
    vector_results: List[Tuple[DocumentChunk, float]],
    keyword_results: List[Tuple[DocumentChunk, float]],
    k_rrf: int = 60,
) -> List[Tuple[DocumentChunk, float]]:
    """Merges vector and lexical ranked lists using Reciprocal Rank Fusion."""
    scores: Dict[int, float] = {}

    for rank, (chunk, _) in enumerate(vector_results):
        scores[chunk.id] = scores.get(chunk.id, 0.0) + (1.0 / (k_rrf + rank + 1))

    for rank, (chunk, _) in enumerate(keyword_results):
        scores[chunk.id] = scores.get(chunk.id, 0.0) + (1.0 / (k_rrf + rank + 1))

    sorted_chunk_ids = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    id_to_chunk = {c.id: c for c, _ in vector_results + keyword_results}
    return [(id_to_chunk[cid], score) for cid, score in sorted_chunk_ids if cid in id_to_chunk]


def _accessible_items_query(db: Session, current_user: Optional[User]):
    query = db.query(KnowledgeItem).filter(KnowledgeItem.status == "Approved")
    if current_user is not None and current_user.role != "Admin":
        query = query.filter(
            or_(
                KnowledgeItem.permission == "Public",
                (
                    (KnowledgeItem.permission == "Department")
                    & (KnowledgeItem.department == current_user.department)
                ),
            )
        )
    return query


def run_hybrid_search(
    query: str,
    db: Session,
    current_user: Optional[User] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Runs permission-aware FAISS vector search + BM25 lexical search with RRF merging."""
    accessible_items = _accessible_items_query(db, current_user).all()
    if not accessible_items:
        return []

    items_by_id = {item.id: item for item in accessible_items}
    accessible_doc_ids = list(items_by_id.keys())

    total_chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id.in_(accessible_doc_ids))
        .count()
    )
    if total_chunks == 0:
        return []

    # 1. Semantic Vector Search (FAISS)
    vector_results: List[Tuple[DocumentChunk, float]] = []
    if faiss_manager.total_vectors > 0:
        query_vector = embedding_model.encode([query])
        search_k = min(max(30, limit * 6), faiss_manager.total_vectors)
        distances, indices = faiss_manager.search(query_vector, k=search_k)

        valid_pairs = [(int(idx), float(dist)) for idx, dist in zip(indices, distances) if idx != -1]
        if valid_pairs:
            faiss_ids = [idx for idx, _ in valid_pairs]
            matching_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.faiss_id.in_(faiss_ids),
                    DocumentChunk.document_id.in_(accessible_doc_ids),
                )
                .all()
            )
            chunk_by_faiss = {c.faiss_id: c for c in matching_chunks}
            for idx, dist in valid_pairs:
                chunk = chunk_by_faiss.get(idx)
                if chunk is not None:
                    vector_results.append((chunk, dist))

    # 2. Keyword Search (BM25) over accessible chunks
    candidates = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id.in_(accessible_doc_ids))
        .order_by(DocumentChunk.id.desc())
        .limit(1000)
        .all()
    )

    keyword_results: List[Tuple[DocumentChunk, float]] = []
    query_tokens = tokenize(query)
    if candidates and query_tokens:
        tokenized_corpus = [tokenize(c.content) for c in candidates]
        non_empty = [(c, toks) for c, toks in zip(candidates, tokenized_corpus) if toks]
        if non_empty:
            bm25 = BM25Okapi([toks for _, toks in non_empty])
            bm25_scores = bm25.get_scores(query_tokens)
            scored = [
                (chunk, float(score))
                for (chunk, _), score in zip(non_empty, bm25_scores)
                if score > 0
            ]
            scored.sort(key=lambda x: x[1], reverse=True)
            keyword_results = scored[:30]

    # 3. Merge via Reciprocal Rank Fusion
    if not keyword_results:
        merged = vector_results[:limit]
    elif not vector_results:
        merged = keyword_results[:limit]
    else:
        merged = reciprocal_rank_fusion(vector_results, keyword_results)[:limit]

    # 4. Format results
    vec_score_map = {c.id: s for c, s in vector_results}
    kw_score_map = {c.id: s for c, s in keyword_results}
    max_kw = max((s for _, s in keyword_results), default=0.0)

    formatted_results: List[Dict[str, Any]] = []
    for chunk, _ in merged:
        doc = items_by_id.get(chunk.document_id)
        doc_title = doc.title if doc else "Unknown Document"
        doc_type = doc.type if doc else "file"
        source_url = doc.source_url if doc else None
        file_path = doc.file_path if doc else None

        meta_info: Dict[str, Any] = {}
        if chunk.metadata_json:
            try:
                meta_info = json.loads(chunk.metadata_json)
            except json.JSONDecodeError:
                meta_info = {}

        if chunk.id in vec_score_map:
            confidence = float(np.clip((vec_score_map[chunk.id] + 1.0) / 2.0, 0.0, 1.0))
        elif chunk.id in kw_score_map and max_kw > 0:
            confidence = float(0.5 + (kw_score_map[chunk.id] / max_kw) * 0.4)
        else:
            confidence = 0.5

        formatted_results.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "title": doc_title,
                "type": doc_type,
                "source_url": source_url,
                "file_path": meta_info.get("file_path", file_path),
                "chunk_content": chunk.content,
                "confidence": round(confidence, 4),
                "meta": meta_info,
            }
        )

    return formatted_results


def generate_ai_answer(query: str, citations: List[Dict[str, Any]]) -> Tuple[str, float, List[str]]:
    """Synthesizes RAG responses using OpenAI when configured or local extractive synthesis."""
    if not citations:
        return (
            "I could not find any matching documents in the indexed knowledge base that you have permission to access.",
            0.0,
            [],
        )

    avg_confidence = sum(c["confidence"] for c in citations) / len(citations)
    top_title = citations[0]["title"]
    suggested_questions = [
        f"Summarize key details from {top_title}",
        f"What related policies or files reference {top_title}?",
        "Show additional implementation details from the top source",
    ]

    if OPENAI_API_KEY:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=OPENAI_API_KEY)
            context_blocks = []
            for i, c in enumerate(citations):
                src = c.get("file_path") or c.get("source_url") or c["title"]
                context_blocks.append(f"Source [{i + 1}] ({src}):\n{c['chunk_content']}")

            system_prompt = (
                "You are NexusQuery AI, an enterprise knowledge discovery assistant. "
                "Answer the user query concisely and accurately using ONLY the provided source context. "
                "Cite sources inline using bracket notation such as [1], [2]. "
                "If the context does not contain enough information, state that clearly."
            )
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Context:\n{chr(10).join(context_blocks)}\n\nQuery: {query}"},
                ],
                temperature=0.2,
            )
            answer = response.choices[0].message.content or ""
            if answer.strip():
                return answer.strip(), avg_confidence, suggested_questions
        except Exception as exc:
            logger.error("OpenAI completion failed (%s). Falling back to local synthesis.", exc)

    query_terms = set(tokenize(query))
    answer_blocks = []
    for idx, cit in enumerate(citations):
        src_name = cit.get("file_path") or cit.get("source_url") or cit["title"]
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cit["chunk_content"]) if s.strip()]
        relevant = [s for s in sentences if query_terms.intersection(tokenize(s))]
        chosen = relevant[:3] if relevant else sentences[:2]
        excerpt = " ".join(chosen) if chosen else cit["chunk_content"][:220]
        answer_blocks.append(f"From **{src_name}**: {excerpt} [{idx + 1}]")

    synthesis = "\n\n".join(answer_blocks)
    synthesis += (
        f"\n\nMatched {len(citations)} indexed source(s); top match is **{top_title}** "
        f"({int(avg_confidence * 100)}% relevance)."
    )
    return synthesis, avg_confidence, suggested_questions


def log_search(
    user_id: int,
    query: str,
    answer: str,
    response_time_ms: int,
    confidence: float,
    failed: bool,
    db: Session,
) -> None:
    try:
        db.add(
            SearchLog(
                user_id=user_id,
                query=query,
                answer=answer,
                response_time_ms=response_time_ms,
                confidence_score=confidence,
                failed_search=failed,
            )
        )
        db.commit()
    except Exception as exc:
        logger.error("Failed to log search query: %s", exc)
        db.rollback()
