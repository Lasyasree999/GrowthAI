"""
GrowthPilot AI — RAG (Retrieval-Augmented Generation) Service
===============================================================
Manages a FAISS vector index for document retrieval, provides
chunking, indexing, search, and augmented generation capabilities.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import faiss
import numpy as np
from sqlalchemy.orm import Session

from config.settings import settings
from models.document import Document, DocumentChunk
from services.groq_service import groq_service
from services.hf_service import hf_service

logger = logging.getLogger(__name__)

# Embedding dimensionality for all-MiniLM-L6-v2
_EMBEDDING_DIM = 384


class RAGService:
    """FAISS-backed retrieval-augmented generation pipeline.

    Attributes:
        index:          The FAISS ``IndexFlatIP`` (inner-product) index.
        chunk_metadata: Parallel list of metadata dicts for each vector
                        in the index.  Each entry carries ``chunk_id``,
                        ``document_id``, and ``content``.
    """

    def __init__(self) -> None:
        self.index: Optional[faiss.Index] = None
        self.chunk_metadata: List[Dict[str, Any]] = []
        self._index_path: Path = settings.faiss_path / "growthpilot.index"
        self._meta_path: Path = settings.faiss_path / "growthpilot_meta.npy"

    # ──────────────────────────────────────────────────────────────────
    # Initialisation / persistence
    # ──────────────────────────────────────────────────────────────────

    def initialize(self) -> None:
        """Load an existing FAISS index from disk or create a fresh one.

        Call this once at application startup.
        """
        try:
            self.load_index()
            logger.info(
                "FAISS index loaded — %d vectors.",
                self.index.ntotal if self.index else 0,
            )
        except Exception:
            logger.info("No existing FAISS index found — creating new one.")
            self.index = faiss.IndexFlatIP(_EMBEDDING_DIM)
            self.chunk_metadata = []
            self.save_index()

    def save_index(self) -> None:
        """Persist the FAISS index and metadata to disk."""
        if self.index is None:
            logger.warning("save_index called but no index exists.")
            return

        try:
            # Ensure directory exists
            self._index_path.parent.mkdir(parents=True, exist_ok=True)

            faiss.write_index(self.index, str(self._index_path))
            np.save(str(self._meta_path), self.chunk_metadata, allow_pickle=True)
            logger.info(
                "FAISS index saved (%d vectors) → %s",
                self.index.ntotal,
                self._index_path,
            )
        except Exception as exc:
            logger.error("Failed to save FAISS index: %s", exc)

    def load_index(self) -> None:
        """Load the FAISS index and metadata from disk.

        Raises:
            FileNotFoundError: If the index file does not exist.
        """
        if not self._index_path.exists():
            raise FileNotFoundError(f"FAISS index not found at {self._index_path}")

        self.index = faiss.read_index(str(self._index_path))

        if self._meta_path.exists():
            loaded = np.load(str(self._meta_path), allow_pickle=True)
            self.chunk_metadata = loaded.tolist()
        else:
            self.chunk_metadata = []

        logger.info(
            "Loaded FAISS index with %d vectors and %d metadata entries.",
            self.index.ntotal,
            len(self.chunk_metadata),
        )

    # ──────────────────────────────────────────────────────────────────
    # Text chunking
    # ──────────────────────────────────────────────────────────────────

    def chunk_text(
        self,
        text: str,
        chunk_size: int = 500,
        overlap: int = 50,
    ) -> List[str]:
        """Split text into overlapping character-level chunks.

        The splitter respects sentence boundaries where possible by
        looking for the last period/newline within the chunk window.

        Args:
            text:       The full document text.
            chunk_size: Maximum characters per chunk.
            overlap:    Number of overlapping characters between
                        consecutive chunks.

        Returns:
            A list of text chunks.
        """
        if not text or not text.strip():
            return []

        text = text.strip()

        # Use configured defaults when the caller passes the defaults
        if chunk_size == 500:
            chunk_size = settings.CHUNK_SIZE
        if overlap == 50:
            overlap = settings.CHUNK_OVERLAP

        chunks: List[str] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(start + chunk_size, text_length)

            # Try to break at a sentence boundary
            if end < text_length:
                # Look for the last sentence-ending character in the window
                last_period = text.rfind(".", start, end)
                last_newline = text.rfind("\n", start, end)
                best_break = max(last_period, last_newline)

                # Only use the break if it's not too close to the start
                if best_break > start + chunk_size // 3:
                    end = best_break + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # Advance the window
            start = end - overlap if end < text_length else text_length

        return chunks

    # ──────────────────────────────────────────────────────────────────
    # Document indexing
    # ──────────────────────────────────────────────────────────────────

    def index_document(self, doc_id: int, text: str, db: Session) -> int:
        """Chunk a document, embed each chunk, and add to the FAISS index.

        Also persists :class:`DocumentChunk` records in the database
        and marks the parent :class:`Document` as indexed.

        Args:
            doc_id: Primary key of the :class:`Document` row.
            text:   The full extracted text of the document.
            db:     Active SQLAlchemy session.

        Returns:
            The number of chunks indexed.
        """
        if self.index is None:
            self.initialize()

        chunks = self.chunk_text(text)
        if not chunks:
            logger.warning("No chunks produced for document %d", doc_id)
            return 0

        # Generate embeddings for all chunks at once
        embeddings = hf_service.get_embeddings(chunks)

        # Persist chunk records
        chunk_records: List[DocumentChunk] = []
        char_offset = 0
        for idx, chunk_text in enumerate(chunks):
            char_start = text.find(chunk_text, char_offset)
            if char_start == -1:
                char_start = char_offset
            char_end = char_start + len(chunk_text)
            char_offset = char_start + 1

            record = DocumentChunk(
                document_id=doc_id,
                chunk_index=idx,
                content=chunk_text,
                char_start=char_start,
                char_end=char_end,
            )
            chunk_records.append(record)

        db.bulk_save_objects(chunk_records)
        db.flush()

        # Re-query to get the generated IDs
        saved_chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == doc_id)
            .order_by(DocumentChunk.chunk_index)
            .all()
        )

        # Add embeddings to FAISS and metadata list
        for chunk_record, embedding in zip(saved_chunks, embeddings):
            self.index.add(embedding.reshape(1, -1))
            self.chunk_metadata.append({
                "chunk_id": chunk_record.id,
                "document_id": doc_id,
                "content": chunk_record.content,
                "chunk_index": chunk_record.chunk_index,
            })

        # Update parent document
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.chunk_count = len(chunks)
            doc.is_indexed = True

        db.commit()
        self.save_index()

        logger.info(
            "Indexed document %d: %d chunks, index now has %d vectors.",
            doc_id,
            len(chunks),
            self.index.ntotal,
        )
        return len(chunks)

    # ──────────────────────────────────────────────────────────────────
    # Search
    # ──────────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Semantic search over the indexed document chunks.

        Args:
            query: Natural-language search query.
            top_k: Number of results to return.

        Returns:
            List of dicts with keys ``chunk_id``, ``content``,
            ``score``, ``document_id``.  Sorted by descending score.
        """
        if self.index is None or self.index.ntotal == 0:
            logger.info("Search called but index is empty.")
            return []

        top_k = min(top_k, self.index.ntotal)

        query_embedding = hf_service.get_embeddings([query])
        scores, indices = self.index.search(query_embedding, top_k)

        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunk_metadata):
                continue
            meta = self.chunk_metadata[idx]
            results.append({
                "chunk_id": meta["chunk_id"],
                "content": meta["content"],
                "score": round(float(score), 4),
                "document_id": meta["document_id"],
            })

        return results

    # ──────────────────────────────────────────────────────────────────
    # RAG query (search + generate)
    # ──────────────────────────────────────────────────────────────────

    def rag_query(
        self,
        query: str,
        db: Session,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Answer a question using retrieved document context + LLM.

        Workflow:
        1. Embed the query and retrieve the most relevant chunks.
        2. Build an augmented prompt containing the context.
        3. Send to Groq for generation.
        4. Return the answer together with source attributions.

        Args:
            query: The user's question.
            db:    Active SQLAlchemy session.
            user_id: Optional user ID to filter documents by ownership.

        Returns:
            Dict with keys ``answer``, ``sources``, ``confidence``.
        """
        # Step 1: Retrieve relevant chunks
        search_results = self.search(query, top_k=settings.RAG_TOP_K)

        if user_id is not None:
            # Filter chunks by user ownership
            user_doc_ids = {d[0] for d in db.query(Document.id).filter(Document.user_id == user_id).all()}
            search_results = [r for r in search_results if r["document_id"] in user_doc_ids]

        if not search_results:
            # No context available — fall back to pure LLM answer
            answer = groq_service.chat_completion(
                messages=[{"role": "user", "content": query}],
                system_prompt=(
                    "You are GrowthPilot AI.  The user is asking a question "
                    "but no relevant documents were found in the knowledge "
                    "base.  Answer to the best of your ability and note that "
                    "the answer is not grounded in uploaded documents."
                ),
            )
            return {
                "answer": answer,
                "sources": [],
                "confidence": 0.3,
            }

        # Step 2: Build context block
        context_parts: List[str] = []
        sources: List[Dict[str, Any]] = []
        for i, result in enumerate(search_results, 1):
            context_parts.append(
                f"[Source {i}] (Score: {result['score']})\n{result['content']}"
            )
            # Look up filename
            doc = db.query(Document).filter(Document.id == result["document_id"]).first()
            filename = doc.filename if doc else f"Document #{result['document_id']}"
            sources.append({
                "filename": filename,
                "content": result["content"][:200] + "..." if len(result["content"]) > 200 else result["content"],
                "score": result["score"],
                "document_id": result["document_id"],
            })

        context_block = "\n\n".join(context_parts)

        # Step 3: Augmented prompt
        system_prompt = (
            "You are GrowthPilot AI — a marketing intelligence assistant.  "
            "Answer the user's question using ONLY the context provided below.  "
            "If the context does not contain enough information, say so.  "
            "Cite your sources using [Source N] notation.\n\n"
            f"--- CONTEXT ---\n{context_block}\n--- END CONTEXT ---"
        )

        answer = groq_service.chat_completion(
            messages=[{"role": "user", "content": query}],
            system_prompt=system_prompt,
        )

        # Confidence heuristic: average of top scores
        avg_score = sum(r["score"] for r in search_results) / len(search_results)
        confidence = round(min(max(avg_score, 0.0), 1.0), 4)

        return {
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
        }

    # ──────────────────────────────────────────────────────────────────
    # Statistics
    # ──────────────────────────────────────────────────────────────────

    def get_stats(self) -> Dict[str, Any]:
        """Return high-level statistics about the RAG index.

        Returns:
            Dict with ``total_vectors``, ``total_documents``,
            ``embedding_dim``, ``index_size_mb``.
        """
        total_vectors = self.index.ntotal if self.index else 0
        unique_docs = set()
        for meta in self.chunk_metadata:
            unique_docs.add(meta.get("document_id"))

        index_size_mb = 0.0
        if self._index_path.exists():
            index_size_mb = round(
                os.path.getsize(self._index_path) / (1024 * 1024), 2
            )

        return {
            "total_vectors": total_vectors,
            "total_documents": len(unique_docs),
            "embedding_dim": _EMBEDDING_DIM,
            "index_size_mb": index_size_mb,
        }


# ── Module-level singleton ──────────────────────────────────────────
rag_service = RAGService()
