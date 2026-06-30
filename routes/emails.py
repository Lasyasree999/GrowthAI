"""
GrowthPilot AI — Email Marketing Generator Routes
===================================================
AI-powered email content generation for marketing campaigns.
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

router = APIRouter(prefix="/emails", tags=["Email Marketing"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def emails_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the email marketing generator page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "email",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/emails.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "emails",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_email(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered email content."""
    try:
        form = await request.form()
        email_type = form.get("email_type", "").strip()
        product = form.get("product", "").strip()
        audience = form.get("audience", "").strip()
        tone = form.get("tone", "").strip()
        cta = form.get("cta", "").strip()

        if not email_type or not product:
            return JSONResponse(
                {"success": False, "error": "Email type and product are required."},
                status_code=400,
            )

        # Call AI service
        result = groq_service.generate_email(
            email_type=email_type,
            product=product,
            audience=audience,
            tone=tone,
            cta=cta,
        )

        # Save to database
        input_data = json.dumps({
            "email_type": email_type,
            "product": product,
            "audience": audience,
            "tone": tone,
            "cta": cta,
        })
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="email",
            title=f"{email_type} Email — {product[:80]}",
            platform="email",
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated {email_type} email for {product[:60]}",
            module="emails",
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
async def email_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return email history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "email",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_email(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an email content item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "email",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Email deleted"})
