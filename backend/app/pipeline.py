import ipaddress
import json
import logging
import os
import re
import threading
import zlib
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import numpy as np
from bs4 import BeautifulSoup

try:
    import faiss  # type: ignore
except Exception as _faiss_exc:
    faiss = None  # type: ignore
    logging.getLogger(__name__).warning(
        "FAISS unavailable (%s). Using pure-NumPy cosine vector index fallback.", _faiss_exc
    )
from sqlalchemy.orm import Session

from app.config import CHUNK_OVERLAP, CHUNK_SIZE, EMBEDDING_MODEL_NAME, FAISS_INDEX_PATH
from app.models import DocumentChunk, KnowledgeItem

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "to", "in", "on",
    "at", "for", "with", "is", "are", "was", "were", "be", "been", "this", "that",
    "it", "of", "from", "by", "as", "about", "into", "using", "used", "will", "can",
}

_TOPIC_KEYWORDS = {
    "Engineering": {"code", "api", "database", "git", "function", "deploy", "server", "docker", "implement", "jwt"},
    "HR": {"leave", "policy", "onboarding", "recruit", "holiday", "employee", "salary", "talent", "manager"},
    "Finance": {"invoice", "budget", "billing", "payment", "revenue", "cost", "audit", "expense"},
    "Operations": {"process", "support", "workflow", "system", "schedule", "office", "equipment", "logistics"},
}


def validate_external_url(url: str, allow_demo: bool = False, allow_git_ssh: bool = False) -> str:
    """Validates external URLs and blocks loopback/link-local SSRF targets."""
    cleaned = url.strip()
    if allow_git_ssh and cleaned.startswith("git@"):
        return cleaned

    parsed = urlparse(cleaned)
    allowed_schemes = {"http", "https"}
    if allow_demo:
        allowed_schemes.update({"demo", "mock"})
    if allow_git_ssh:
        allowed_schemes.add("ssh")

    if parsed.scheme.lower() not in allowed_schemes or not parsed.netloc:
        raise ValueError(f"Unsupported or invalid URL: {url}")

    if parsed.scheme.lower() in {"demo", "mock"}:
        return cleaned

    hostname = (parsed.hostname or "").lower()
    if hostname in {"localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal"}:
        if not (allow_demo and hostname.endswith(".local")):
            raise ValueError("Internal or loopback hosts are not allowed")

    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise ValueError("Private or reserved IP addresses are not allowed")
    except ValueError as exc:
        if "not allowed" in str(exc):
            raise

    return cleaned


class NexusEmbeddingModel:
    """Wraps SentenceTransformer with a deterministic local fallback for offline environments."""

    def __init__(self) -> None:
        self.model = None
        self.dimension = 384
        self.is_semantic_model = False
        try:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading sentence-transformer model: %s", EMBEDDING_MODEL_NAME)
            self.model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            self.dimension = int(self.model.get_sentence_embedding_dimension())
            self.is_semantic_model = True
            logger.info("Embedding model loaded (dimension=%d)", self.dimension)
        except Exception as exc:
            logger.warning(
                "Could not load SentenceTransformer (%s). Using deterministic hash embeddings (dim=%d).",
                exc,
                self.dimension,
            )

    def encode(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype="float32")

        if self.model is not None:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return np.asarray(embeddings, dtype="float32")

        embeddings_list = []
        for text in texts:
            vec = np.zeros(self.dimension, dtype="float32")
            words = re.findall(r"\w+", text.lower())
            if words:
                for i, word in enumerate(words):
                    digest = zlib.crc32(word.encode("utf-8"))
                    idx = digest % self.dimension
                    vec[idx] += 1.0 + (i % 3) * 0.25
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec = vec / norm
            else:
                vec[0] = 1.0
            embeddings_list.append(vec)
        return np.asarray(embeddings_list, dtype="float32")


embedding_model = NexusEmbeddingModel()


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms > 0, norms, 1.0)
    return (vectors / norms).astype("float32")


class FAISSIndexManager:
    """Thread-safe persistent vector index manager (FAISS with NumPy cosine fallback)."""

    def __init__(self, path: str = FAISS_INDEX_PATH, dimension: int = 384) -> None:
        self.path = path
        self.dimension = dimension
        self._lock = threading.RLock()
        self._use_faiss = faiss is not None
        self.index: Any = faiss.IndexFlatIP(self.dimension) if self._use_faiss else None
        self._vectors: np.ndarray = np.zeros((0, self.dimension), dtype="float32")
        self._initialize_index()

    def _initialize_index(self) -> None:
        with self._lock:
            os.makedirs(self.path, exist_ok=True)
            if self._use_faiss:
                index_file = os.path.join(self.path, "index.faiss")
                if os.path.exists(index_file):
                    try:
                        loaded = faiss.read_index(index_file)
                        if loaded.d == self.dimension:
                            self.index = loaded
                            logger.info("Loaded FAISS index from %s (%d vectors)", index_file, self.index.ntotal)
                            return
                        logger.warning(
                            "FAISS index dimension mismatch (%d != %d). Recreating index.",
                            loaded.d,
                            self.dimension,
                        )
                    except Exception as exc:
                        logger.error("Error reading FAISS index (%s). Recreating.", exc)
                self.index = faiss.IndexFlatIP(self.dimension)
                self.save()
                logger.info("Initialized empty FAISS index at %s (dimension=%d)", index_file, self.dimension)
            else:
                npy_file = os.path.join(self.path, "vectors.npy")
                if os.path.exists(npy_file):
                    try:
                        loaded_vecs = np.load(npy_file)
                        if loaded_vecs.ndim == 2 and loaded_vecs.shape[1] == self.dimension:
                            self._vectors = loaded_vecs.astype("float32")
                            logger.info("Loaded NumPy vector index from %s (%d vectors)", npy_file, len(self._vectors))
                            return
                    except Exception as exc:
                        logger.error("Error reading NumPy vector index (%s). Recreating.", exc)
                self._vectors = np.zeros((0, self.dimension), dtype="float32")
                self.save()
                logger.info("Initialized empty NumPy vector index at %s (dimension=%d)", npy_file, self.dimension)

    def save(self) -> None:
        with self._lock:
            os.makedirs(self.path, exist_ok=True)
            if self._use_faiss:
                index_file = os.path.join(self.path, "index.faiss")
                faiss.write_index(self.index, index_file)
            else:
                npy_file = os.path.join(self.path, "vectors.npy")
                np.save(npy_file, self._vectors)

    def add_vectors(self, vectors: np.ndarray) -> List[int]:
        if vectors.size == 0:
            return []
        vecs = np.ascontiguousarray(vectors, dtype="float32")
        if vecs.ndim == 1:
            vecs = vecs.reshape(1, -1)
        vecs = _l2_normalize(vecs)
        with self._lock:
            if self._use_faiss:
                start_id = int(self.index.ntotal)
                self.index.add(vecs)
                self.save()
                return list(range(start_id, int(self.index.ntotal)))
            start_id = len(self._vectors)
            self._vectors = np.vstack([self._vectors, vecs]) if start_id > 0 else vecs
            self.save()
            return list(range(start_id, len(self._vectors)))

    def search(self, query_vector: np.ndarray, k: int = 5) -> Tuple[np.ndarray, np.ndarray]:
        with self._lock:
            total = self.total_vectors
            if total == 0 or k <= 0:
                return np.array([], dtype="float32"), np.array([], dtype="int64")
            q = np.ascontiguousarray(query_vector, dtype="float32")
            if q.ndim == 1:
                q = q.reshape(1, -1)
            q = _l2_normalize(q)
            actual_k = min(k, total)
            if self._use_faiss:
                distances, indices = self.index.search(q, actual_k)
                return distances[0], indices[0]
            scores = np.dot(self._vectors, q[0])
            top_indices = np.argsort(-scores)[:actual_k].astype("int64")
            top_scores = scores[top_indices].astype("float32")
            return top_scores, top_indices

    def rebuild(self, vectors: np.ndarray) -> List[int]:
        with self._lock:
            if self._use_faiss:
                self.index = faiss.IndexFlatIP(self.dimension)
            else:
                self._vectors = np.zeros((0, self.dimension), dtype="float32")
            if vectors.size == 0:
                self.save()
                return []
            return self.add_vectors(vectors)

    @property
    def total_vectors(self) -> int:
        with self._lock:
            if self._use_faiss:
                return int(self.index.ntotal)
            return len(self._vectors)


faiss_manager = FAISSIndexManager(dimension=embedding_model.dimension)


# --- Text Parsers ---

def extract_text_from_pdf(file_path: str) -> List[Tuple[int, str]]:
    pages: List[Tuple[int, str]] = []
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages.append((i + 1, text))
    except Exception as exc:
        logger.error("Error reading PDF %s: %s", file_path, exc)
    return pages


def extract_text_from_docx(file_path: str) -> str:
    try:
        from docx import Document as DocxDocument

        doc = DocxDocument(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text)
    except Exception as exc:
        logger.error("Error reading DOCX %s: %s", file_path, exc)
        return ""


def extract_text_from_pptx(file_path: str) -> str:
    try:
        from pptx import Presentation as PptxPresentation

        prs = PptxPresentation(file_path)
        text_runs = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    text_runs.append(shape.text)
        return "\n".join(text_runs)
    except Exception as exc:
        logger.error("Error reading PPTX %s: %s", file_path, exc)
        return ""


def extract_text_from_html(html_content: str) -> str:
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return soup.get_text(separator="\n")
    except Exception as exc:
        logger.error("Error parsing HTML: %s", exc)
        return html_content


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"[\r\n]+", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


def split_text_into_chunks(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[str]:
    if not text:
        return []

    separators = ["\n\n", "\n", " "]
    chunks: List[str] = []
    current_idx = 0
    total_len = len(text)
    safe_overlap = min(chunk_overlap, max(0, chunk_size - 1))

    while current_idx < total_len:
        end_idx = min(current_idx + chunk_size, total_len)

        if end_idx < total_len:
            for sep in separators:
                last_sep = text.rfind(sep, current_idx, end_idx)
                if last_sep != -1 and last_sep > current_idx + (chunk_size // 2):
                    end_idx = last_sep + len(sep)
                    break

        chunk = text[current_idx:end_idx].strip()
        if chunk:
            chunks.append(chunk)

        if end_idx >= total_len:
            break
        next_idx = end_idx - safe_overlap
        current_idx = next_idx if next_idx > current_idx else end_idx

    return chunks


def extract_metadata_from_chunk(chunk: str, doc_title: str) -> Dict[str, Any]:
    clean_c = chunk.strip()
    words = re.findall(r"\b[a-zA-Z]{4,15}\b", clean_c.lower())
    filtered_words = [w for w in words if w not in _STOPWORDS]

    kw_counts: Dict[str, int] = {}
    for w in filtered_words:
        kw_counts[w] = kw_counts.get(w, 0) + 1
    sorted_kws = sorted(kw_counts.items(), key=lambda x: x[1], reverse=True)
    keywords = [kw[0] for kw in sorted_kws[:6]]

    topic_scores = {topic: 0 for topic in _TOPIC_KEYWORDS}
    for word in words:
        for topic, terms in _TOPIC_KEYWORDS.items():
            if word in terms:
                topic_scores[topic] += 1

    max_topic = max(topic_scores, key=lambda t: topic_scores[t])
    topic = max_topic if topic_scores[max_topic] > 0 else "General Knowledge"

    entities = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", chunk)
    filtered_entities = sorted({e for e in entities if e.lower() not in _STOPWORDS and len(e) > 2})

    sentences = re.split(r"(?<=[.!?])\s+", clean_c)
    summary = sentences[0] if sentences else clean_c[:120]
    if len(summary) > 150:
        summary = summary[:147] + "..."

    return {
        "summary": summary,
        "keywords": ", ".join(keywords),
        "topic": topic,
        "named_entities": ", ".join(filtered_entities[:8]),
    }


def index_knowledge_chunks(
    db: Session,
    knowledge_item: KnowledgeItem,
    chunk_entries: List[Tuple[str, Dict[str, Any], Optional[str]]],
) -> int:
    """Replaces existing chunks for a KnowledgeItem and embeds/persists the new chunks."""
    db.query(DocumentChunk).filter(DocumentChunk.document_id == knowledge_item.id).delete()
    db.flush()

    if not chunk_entries:
        db.commit()
        return 0

    texts = [entry[0] for entry in chunk_entries]
    embeddings = embedding_model.encode(texts)
    faiss_ids = faiss_manager.add_vectors(embeddings)

    for i, (chunk_txt, meta_json, topic_override) in enumerate(chunk_entries):
        meta_bloom = extract_metadata_from_chunk(chunk_txt, knowledge_item.title)
        db.add(
            DocumentChunk(
                document_id=knowledge_item.id,
                content=chunk_txt,
                summary=meta_bloom["summary"],
                keywords=meta_bloom["keywords"],
                topic=topic_override or meta_bloom["topic"],
                named_entities=meta_bloom["named_entities"],
                faiss_id=faiss_ids[i],
                metadata_json=json.dumps(meta_json),
            )
        )

    db.commit()
    return len(chunk_entries)
