"""
GrowthPilot AI — Marketing Funnel Optimizer Routes
====================================================
AI-powered funnel analysis and optimization recommendations.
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

router = APIRouter(prefix="/funnel", tags=["Marketing Funnel"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def funnel_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the funnel optimizer page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "funnel",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/funnel.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "funnel",
            "history": history,
        },
    )


@router.post("/analyze")
async def analyze_funnel(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze and optimize a marketing funnel with AI."""
    try:
        form = await request.form()
        funnel_data = form.get("funnel_data", "").strip()

        if not funnel_data:
            return JSONResponse(
                {"success": False, "error": "Funnel data is required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.analyze_funnel(
            funnel_data=funnel_data,
        )

        # Save to database
        input_data = json.dumps({"funnel_data": funnel_data[:500]})
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="funnel",
            title=f"Funnel Analysis — {funnel_data[:60]}...",
            platform="funnel",
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description="Completed marketing funnel optimization analysis",
            module="funnel",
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
async def funnel_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return funnel analysis history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "funnel",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_funnel_analysis(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a funnel analysis item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "funnel",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Funnel analysis deleted"})
