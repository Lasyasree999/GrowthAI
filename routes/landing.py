"""
GrowthPilot AI — AI Landing Page Generator Routes
===================================================
AI-powered landing page content generation with live preview.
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

router = APIRouter(prefix="/landing", tags=["Landing Pages"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def landing_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render the landing page generator page."""
    history = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "landing_page",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse(
        "modules/landing.html",
        {
            "request": request,
            "current_user": current_user,
            "active_page": "landing",
            "history": history,
        },
    )


@router.post("/generate")
async def generate_landing_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered landing page content."""
    try:
        form = await request.form()
        product = form.get("product", "").strip()
        target_audience = form.get("target_audience", "").strip()
        usp = form.get("usp", "").strip()

        if not product:
            return JSONResponse(
                {"success": False, "error": "Product is required."},
                status_code=400,
            )

        import urllib.parse
        
        # Build landing page design prompt
        sd_prompt = (
            f"A sleek modern landing page user interface mockup for {product}, "
            f"target audience: {target_audience}, unique selling proposition: {usp}, "
            f"web design, high-quality layout, 8k resolution, UI/UX professional web page mockup"
        )
        quoted_prompt = urllib.parse.quote(sd_prompt)
        image_url = f"https://image.pollinations.ai/p/{quoted_prompt}?width=1280&height=800&nologo=true"
        
        result = {
            "image_url": image_url,
            "prompt": sd_prompt,
            "product": product,
            "target_audience": target_audience,
            "usp": usp
        }

        # Save to database
        input_data = json.dumps({
            "product": product,
            "target_audience": target_audience,
            "usp": usp,
        })
        content_record = GeneratedContent(
            user_id=current_user.id,
            content_type="landing_page",
            title=f"Landing Page — {product[:80]}",
            platform="landing_page",
            input_data=input_data,
            content=json.dumps(result) if isinstance(result, dict) else result,
        )
        db.add(content_record)

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action="generated",
            description=f"Generated landing page for {product[:60]}",
            module="landing",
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
async def landing_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return landing page history as JSON."""
    items = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "landing_page",
        )
        .order_by(GeneratedContent.created_at.desc())
        .limit(50)
        .all()
    )
    return JSONResponse({"success": True, "items": [i.to_dict() for i in items]})


@router.delete("/{content_id}")
async def delete_landing_page(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a landing page item."""
    item = (
        db.query(GeneratedContent)
        .filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user.id,
            GeneratedContent.content_type == "landing_page",
        )
        .first()
    )
    if not item:
        return JSONResponse({"success": False, "error": "Not found"}, status_code=404)
    db.delete(item)
    db.commit()
    return JSONResponse({"success": True, "message": "Landing page deleted"})
