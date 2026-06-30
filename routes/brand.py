"""
GrowthPilot AI — Brand Voice Analyzer Routes
==============================================
AI-powered brand voice analysis and consistency scoring.
"""

from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database.db import get_db
from services.auth_service import get_current_user
from services.groq_service import groq_service
from models.user import User
from models.content import GeneratedContent
from models.activity import ActivityLog
import json
import traceback

router = APIRouter(prefix="/brand", tags=["Brand Voice"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def brand_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the brand voice analyzer page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "brand",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/brand.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "brand",
            "history": history,
        },
    )


@router.post("/analyze")
async def analyze_brand_voice(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze brand voice with AI."""
    try:
        form = await request.form()
        brand_text = form.get("brand_text", "").strip()

        if not brand_text:
            return JSONResponse(
                {"success": False, "error": "Brand text is required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.analyze_brand_voice(
            brand_text=brand_text,
        )

        # Save to database
        input_data = json.dumps({"brand_text": brand_text[:500]})
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="brand",
            title=f"Brand Voice Analysis — {brand_text[:50]}...",
            platform="brand",
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description="Completed brand voice analysis",
            module="brand",
            ip_address=request.client.host if request.client else None,
        )
        db.add(activity)
        db.commit()

        return JSONResponse(
            {
                "success": True,
                "result": result if isinstance(result, dict) else {"content": result},
                "content_id": content_record.id,
            }
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            {"success": False, "error": str(e)}, status_code=500
        )


@router.get("/history")
async def brand_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return brand analysis history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "brand",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_brand_analysis(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a brand analysis item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "brand",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Brand analysis deleted"})
