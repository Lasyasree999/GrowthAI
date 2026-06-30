"""
GrowthPilot AI — Document Upload & Management Routes
======================================================
Upload, manage, and index documents for RAG.
"""

import os
import json
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, Request, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.db import get_db
from services.auth_service import get_current_user
from models.user import User
from models.document import Document, DocumentChunk
from models.activity import ActivityLog
from config.settings import settings
from utils.helpers import format_file_size

router = APIRouter(prefix="/documents", tags=["Documents"])
templates = Jinja2Templates(directory="templates")

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "csv"}


def _extract_text(file_path: str, file_type: str) -> str:
    """Extract text content from various file types."""
    text = ""
    try:
        if file_type == "txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        elif file_type == "csv":
            import csv
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.reader(f)
                rows = [", ".join(row) for row in reader]
                text = "\n".join(rows)
        elif file_type == "pdf":
            try:
                import PyPDF2
                with open(file_path, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except ImportError:
                text = "[PDF text extraction requires PyPDF2]"
        elif file_type == "docx":
            try:
                import docx
                doc = docx.Document(file_path)
                text = "\n".join([p.text for p in doc.paragraphs if p.text])
            except ImportError:
                text = "[DOCX text extraction requires python-docx]"
    except Exception as e:
        text = f"[Error extracting text: {str(e)}]"
    return text


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list:
    """Split text into overlapping chunks."""
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append({
                "content": chunk.strip(),
                "char_start": start,
                "char_end": min(end, len(text)),
            })
        start = end - overlap
    return chunks


@router.get("/")
async def documents_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all uploaded documents."""
    documents = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )

    # Add formatted file sizes
    docs_data = []
    for doc in documents:
        d = doc.to_dict()
        d["file_size_formatted"] = format_file_size(doc.file_size)
        docs_data.append(d)

    return templates.TemplateResponse(
        request=request,
        name="modules/documents.html",
        context={
            "request": request,
            "current_user": current_user,
            "active_page": "documents",
            "documents": docs_data,
            "total_docs": len(documents),
            "indexed_count": sum(1 for d in documents if d.is_indexed),
        },
    )


@router.post("/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    category: str = Form("general"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a document, extract text, and index for RAG."""
    try:
        # Validate file type
        ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        if ext not in ALLOWED_EXTENSIONS:
            return JSONResponse(
                {"success": False, "error": f"File type .{ext} not allowed. Use: {', '.join(ALLOWED_EXTENSIONS)}"},
                status_code=400,
            )

        # Save file
        upload_dir = settings.upload_path / str(current_user.id)
        upload_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = upload_dir / safe_filename

        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        file_size = len(content)

        # Extract text
        text_content = _extract_text(str(file_path), ext)

        # Create document record
        doc = Document(
            user_id=current_user.id,
            filename=file.filename,
            file_type=ext,
            file_path=str(file_path),
            file_size=file_size,
            text_content=text_content if text_content else None,
            category=category,
            is_indexed=False,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        # Chunk and index
        chunks = _chunk_text(text_content, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        for i, chunk_data in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=i,
                content=chunk_data["content"],
                char_start=chunk_data["char_start"],
                char_end=chunk_data["char_end"],
            )
            db.add(chunk)

        doc.chunk_count = len(chunks)

        # Try RAG indexing
        try:
            from services.rag_service import rag_service
            rag_service.index_document(doc.id, text_content, db=db)
            doc.is_indexed = True
        except Exception:
            doc.is_indexed = bool(chunks)

        db.commit()

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="uploaded",
            description=f"Uploaded document: {file.filename} ({format_file_size(file_size)})",
            module="documents",
        )
        db.add(activity)
        db.commit()

        return JSONResponse({
            "success": True,
            "document": doc.to_dict(),
            "chunks": len(chunks),
            "message": f"Document uploaded and indexed ({len(chunks)} chunks)",
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a document and its chunks."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        return JSONResponse({"success": False, "error": "Document not found"}, status_code=404)

    # Delete file from disk
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except Exception:
        pass

    # Delete chunks
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()

    # Delete document record
    filename = doc.filename
    db.delete(doc)
    db.commit()

    # Log activity
    activity = ActivityLog(
        user_id=current_user.id,
        action="deleted",
        description=f"Deleted document: {filename}",
        module="documents",
    )
    db.add(activity)
    db.commit()

    return JSONResponse({
        "success": True,
        "message": f"Document '{filename}' deleted",
    })
