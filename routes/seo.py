"""
GrowthPilot AI — SEO Optimization Studio Routes
=================================================
AI-powered SEO content optimization and generation.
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

router = APIRouter(prefix="/seo", tags=["SEO"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def seo_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the SEO optimization studio page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "seo",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/seo.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "seo",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_seo_content(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered SEO-optimized content."""
    try:
        form = await request.form()
        topic = form.get("topic", "").strip()
        keywords = form.get("keywords", "").strip()
        content_type = form.get("content_type", "").strip()

        if not topic:
            return JSONResponse(
                {"success": False, "error": "Topic is required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.generate_seo_content(
            topic=topic,
            keywords=keywords,
            content_type=content_type,
        )

        # Save to database
        input_data = json.dumps({
            "topic": topic,
            "keywords": keywords,
            "content_type": content_type,
        })
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="seo",
            title=f"SEO {content_type} — {topic[:80]}",
            platform="seo",
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated SEO {content_type} content for {topic[:60]}",
            module="seo",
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
async def seo_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return SEO content history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "seo",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_seo_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an SEO content item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "seo",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "SEO content deleted"})
