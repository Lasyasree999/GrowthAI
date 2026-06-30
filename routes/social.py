"""
GrowthPilot AI — Social Media Content Studio Routes
=====================================================
AI-powered social media content generation for all major platforms.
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

router = APIRouter(prefix="/social", tags=["Social Media"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def social_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the social media content studio page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "social",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/social.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "social",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_social_content(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered social media content."""
    try:
        form = await request.form()
        topic = form.get("topic", "").strip()
        platform = form.get("platform", "").strip()
        tone = form.get("tone", "").strip()
        target_audience = form.get("target_audience", "").strip()

        if not topic or not platform:
            return JSONResponse(
                {"success": False, "error": "Topic and platform are required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.generate_social_content(
            topic=topic,
            platform=platform,
            tone=tone,
            target_audience=target_audience,
        )

        # Save to database
        input_data = json.dumps({
            "topic": topic,
            "platform": platform,
            "tone": tone,
            "target_audience": target_audience,
        })
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="social",
            title=f"{platform} — {topic[:80]}",
            platform=platform,
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated {platform} social content about {topic[:60]}",
            module="social",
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
async def social_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return social content history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "social",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_social_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a social content item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "social",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Content deleted"})
