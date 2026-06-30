"""
GrowthPilot AI — RAG Marketing Knowledge Base Routes
======================================================
Query knowledge base with RAG, semantic search, view stats.
"""

import json
from datetime import datetime
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from models.user import User
from models.document import Document, DocumentChunk
from models.activity import ActivityLog

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def knowledge_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the knowledge base page with stats."""
    total_docs = db.query(Document).filter(Document.user_id == current_user.id).count()
    indexed_docs = db.query(Document).filter(Document.user_id == current_user.id, Document.is_indexed == True).count()
    total_chunks = (
        db.query(DocumentChunk)
        .join(Document)
        .filter(Document.user_id == current_user.id)
        .count()
    )

    return templates.TemplateResponse(
        request=request,
        name="modules/knowledge.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "knowledge",
            "total_docs": total_docs,
            "indexed_docs": indexed_docs,
            "total_chunks": total_chunks,
        },
    )


@router.post("/query")
async def query_knowledge(
    request: Request,
    query: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Query the knowledge base using RAG."""
    try:
        # Try RAG service first
        try:
            from services.rag_service import rag_service
            rag_result = rag_service.rag_query(query, db=db, user_id=current_user.id)

            if isinstance(rag_result, dict):
                answer = rag_result.get("answer", "")
                sources = rag_result.get("sources", [])
                chunks = rag_result.get("chunks", [])
            else:
                answer = str(rag_result)
                sources = []
                chunks = []
        except ImportError:
            # Fallback: search chunks directly
            answer = None
            sources = []
            chunks = []

            # Text search in chunks
            matching_chunks = (
                db.query(DocumentChunk)
                .join(Document)
                .filter(
                    Document.user_id == current_user.id,
                    DocumentChunk.content.ilike(f"%{query}%"),
                )
                .limit(10)
                .all()
            )

            if matching_chunks:
                chunks = []
                seen_docs = set()
                for chunk in matching_chunks:
                    doc = db.query(Document).filter(Document.id == chunk.document_id).first()
                    chunk_info = {
                        "content": chunk.content,
                        "chunk_index": chunk.chunk_index,
                        "document_name": doc.filename if doc else "Unknown",
                        "document_id": chunk.document_id,
                        "confidence": 0.75,
                    }
                    chunks.append(chunk_info)
                    if doc and doc.id not in seen_docs:
                        sources.append({
                            "document_name": doc.filename,
                            "document_id": doc.id,
                            "file_type": doc.file_type,
                            "confidence": 0.75,
                        })
                        seen_docs.add(doc.id)

                # Generate answer from Groq using context
                context_text = "\n\n".join([c["content"] for c in chunks[:5]])
                try:
                    from services.groq_service import groq_service
                    messages = [
                        {"role": "system", "content": "You are a knowledgeable marketing assistant. Answer the user's question based on the provided context. Cite the sources when possible."},
                        {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}"},
                    ]
                    ai_response = groq_service.chat_completion(messages)
                    answer = ai_response if isinstance(ai_response, str) else ai_response.get("content", "")
                except Exception:
                    answer = f"Found {len(chunks)} relevant excerpts from your documents. Review the source chunks below for information related to: {query}"
            else:
                answer = "No relevant information found in your knowledge base. Try uploading more documents or refining your query."

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="queried",
            description=f"Knowledge base query: {query[:100]}",
            module="knowledge",
        )
        db.add(activity)
        db.commit()

        return JSONResponse({
            "success": True,
            "answer": answer,
            "sources": sources,
            "chunks": chunks,
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@router.post("/search")
async def semantic_search(
    request: Request,
    query: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Perform semantic search across the knowledge base."""
    try:
        results = []

        try:
            from services.rag_service import rag_service
            search_results = rag_service.search(query)
            # Filter results by user ownership
            user_doc_ids = {d[0] for d in db.query(Document.id).filter(Document.user_id == current_user.id).all()}
            if isinstance(search_results, list):
                results = [r for r in search_results if r.get("document_id") in user_doc_ids]
            elif isinstance(search_results, dict):
                results = search_results.get("results", [])
        except (ImportError, Exception):
            # Fallback text search
            matching_chunks = (
                db.query(DocumentChunk)
                .join(Document)
                .filter(
                    Document.user_id == current_user.id,
                    DocumentChunk.content.ilike(f"%{query}%"),
                )
                .limit(20)
                .all()
            )

            for chunk in matching_chunks:
                doc = db.query(Document).filter(Document.id == chunk.document_id).first()
                results.append({
                    "content": chunk.content,
                    "document_name": doc.filename if doc else "Unknown",
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "score": 0.7,
                })

        return JSONResponse({
            "success": True,
            "results": results,
            "total": len(results),
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)
